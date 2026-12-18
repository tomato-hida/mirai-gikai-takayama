/**
 * 大きい表を、束に分けて入れる（高山市版。2026-12-18）
 *
 * 1回の要求が大きいと、クラウドの前にある Cloudflare が時間切れ（Error 524）を返すことがある
 * （令和5年9月を足した seed で、一般質問を1回・約8.3MB で送って止まった）。
 * そこで、行を JSON にしたときの大きさで束に分け、1回の要求がおおよそ maxBytes を超えないようにする。
 * 1行で maxBytes を超えるものは、その1行で1束にする（行を割ることはしない）。
 *
 * 束が失敗したら、間をあけて retries 回までやり直す。やり直しは、同じ行が2回入らないように、
 * 表のキー（onConflict）で重なりを飛ばす形（upsert の ignoreDuplicates）で送る
 * （時間切れでも、相手の側では入っていることがあるため）。
 * それでも駄目なら、どの表の何件目まで入ったかを書いた SeedBatchError で止まる。
 * 入れ終わったら、表の行の数が送った行の数と同じかを数えて確かめる。
 */

export const DEFAULT_MAX_BYTES = 1_000_000;
export const DEFAULT_RETRY_WAITS_MS = [2_000, 5_000, 10_000];

export function rowBytes(row: unknown): number {
  return Buffer.byteLength(JSON.stringify(row), "utf8");
}

/** 行を、JSON の大きさの合計が maxBytes を超えない束に分ける（並びは変えない） */
export function makeBatches<T>(rows: readonly T[], maxBytes = DEFAULT_MAX_BYTES): T[][] {
  const batches: T[][] = [];
  let cur: T[] = [];
  let curBytes = 2; // 配列の [ ]
  for (const row of rows) {
    const b = rowBytes(row) + 1; // 区切りの ,
    if (cur.length > 0 && curBytes + b > maxBytes) {
      batches.push(cur);
      cur = [];
      curBytes = 2;
    }
    cur.push(row);
    curBytes += b;
  }
  if (cur.length > 0) batches.push(cur);
  return batches;
}

export class SeedBatchError extends Error {
  constructor(
    public readonly table: string,
    public readonly insertedRows: number,
    public readonly totalRows: number,
    public readonly batchNo: number,
    public readonly batchCount: number,
    cause: string
  ) {
    super(
      `${table}: 束 ${batchNo}/${batchCount} が、やり直しても入りませんでした。` +
        `入ったのは ${totalRows} 件のうち ${insertedRows} 件目まで（${insertedRows + 1} 件目から入っていません）。原因: ${cause}`
    );
    this.name = "SeedBatchError";
  }
}

/** 1つの束を送る関数。retry が true のときは、キーで重なりを飛ばして送る */
export type SendBatch<T> = (rows: T[], retry: boolean) => Promise<{ error: string | null }>;

export interface InsertStats {
  table: string;
  rows: number;
  batches: number;
  retries: number;
  maxRequestBytes: number;
}

export async function insertInBatches<T>(
  table: string,
  rows: readonly T[],
  send: SendBatch<T>,
  opts: {
    maxBytes?: number;
    retryWaitsMs?: number[];
    sleep?: (ms: number) => Promise<void>;
    log?: (line: string) => void;
  } = {}
): Promise<InsertStats> {
  const maxBytes = opts.maxBytes ?? DEFAULT_MAX_BYTES;
  const waits = opts.retryWaitsMs ?? DEFAULT_RETRY_WAITS_MS;
  const sleep = opts.sleep ?? ((ms: number) => new Promise<void>((r) => setTimeout(r, ms)));
  const log = opts.log ?? ((line: string) => console.log(line));
  const batches = makeBatches(rows, maxBytes);
  let inserted = 0;
  let retries = 0;
  let maxRequestBytes = 0;
  for (const [i, batch] of batches.entries()) {
    const bytes = rowBytes(batch);
    maxRequestBytes = Math.max(maxRequestBytes, bytes);
    let lastError = "";
    let ok = false;
    for (let attempt = 0; attempt <= waits.length; attempt++) {
      if (attempt > 0) {
        retries++;
        log(`   ↻ ${table} 束 ${i + 1}/${batches.length}：${waits[attempt - 1] / 1000}秒待って、やり直し ${attempt} 回目（前の原因: ${lastError.slice(0, 120)}）`);
        await sleep(waits[attempt - 1]);
      }
      let error: string | null;
      try {
        ({ error } = await send(batch, attempt > 0));
      } catch (e) {
        error = e instanceof Error ? e.message : String(e);
      }
      if (!error) {
        ok = true;
        break;
      }
      lastError = error;
    }
    if (!ok) {
      throw new SeedBatchError(table, inserted, rows.length, i + 1, batches.length, lastError.slice(0, 300));
    }
    inserted += batch.length;
    log(`   ${table} 束 ${i + 1}/${batches.length}：${batch.length} 件・${(bytes / 1_000_000).toFixed(2)}MB（${inserted}/${rows.length}）`);
  }
  return { table, rows: rows.length, batches: batches.length, retries, maxRequestBytes };
}

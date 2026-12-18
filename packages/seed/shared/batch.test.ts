import { describe, expect, it } from "vitest";
import {
  type SendBatch,
  SeedBatchError,
  insertInBatches,
  makeBatches,
  rowBytes,
} from "./batch";

const row = (n: number, size: number) => ({ n, text: "あ".repeat(size) });
const noSleep = async () => {};
const quiet = () => {};

describe("makeBatches", () => {
  it("並びを変えずに、束の大きさが上限を超えないように分ける", () => {
    const rows = Array.from({ length: 10 }, (_, i) => row(i, 100)); // 1行 約310バイト
    const batches = makeBatches(rows, 1000);
    expect(batches.flat()).toEqual(rows);
    for (const b of batches) expect(rowBytes(b)).toBeLessThanOrEqual(1000);
    expect(batches.length).toBeGreaterThan(1);
  });

  it("1行で上限を超えるものは、その1行で1束にする", () => {
    const rows = [row(0, 10), row(1, 1000), row(2, 10)];
    const batches = makeBatches(rows, 500);
    expect(batches.map((b) => b.map((r) => r.n))).toEqual([[0], [1], [2]]);
  });

  it("空なら束も0", () => {
    expect(makeBatches([], 1000)).toEqual([]);
  });
});

describe("insertInBatches", () => {
  it("束ごとに送り、件数・束の数・いちばん大きい要求を返す", async () => {
    const rows = Array.from({ length: 6 }, (_, i) => row(i, 100));
    const sent: number[][] = [];
    const send: SendBatch<(typeof rows)[number]> = async (b) => {
      sent.push(b.map((r) => r.n));
      return { error: null };
    };
    const st = await insertInBatches("t", rows, send, { maxBytes: 700, sleep: noSleep, log: quiet });
    expect(sent.flat()).toEqual([0, 1, 2, 3, 4, 5]);
    expect(st.batches).toBe(sent.length);
    expect(st.retries).toBe(0);
    expect(st.maxRequestBytes).toBeLessThanOrEqual(700);
  });

  it("失敗した束は、待ってから、重なりを飛ばす形でやり直す", async () => {
    const rows = [row(0, 10), row(1, 10)];
    const calls: boolean[] = [];
    const waits: number[] = [];
    const send: SendBatch<(typeof rows)[number]> = async (_b, retry) => {
      calls.push(retry);
      return { error: calls.length < 3 ? "524" : null };
    };
    const st = await insertInBatches("t", rows, send, {
      retryWaitsMs: [10, 20, 30],
      sleep: async (ms) => {
        waits.push(ms);
      },
      log: quiet,
    });
    expect(calls).toEqual([false, true, true]);
    expect(waits).toEqual([10, 20]);
    expect(st.retries).toBe(2);
  });

  it("投げられた例外も失敗として数え、やり直す", async () => {
    let n = 0;
    const send: SendBatch<{ n: number }> = async () => {
      n++;
      if (n === 1) throw new Error("fetch failed");
      return { error: null };
    };
    const st = await insertInBatches("t", [{ n: 0 }], send, { sleep: noSleep, log: quiet });
    expect(st.retries).toBe(1);
  });

  it("やり直しても駄目なら、何件目まで入ったかを書いて止まる（あとの束は送らない）", async () => {
    const rows = Array.from({ length: 6 }, (_, i) => row(i, 100));
    let sends = 0;
    const send: SendBatch<(typeof rows)[number]> = async (b) => {
      sends++;
      return { error: b[0].n >= 2 ? "Error code 524" : null };
    };
    const p = insertInBatches("general_questions", rows, send, {
      maxBytes: 700,
      retryWaitsMs: [1, 1, 1],
      sleep: noSleep,
      log: quiet,
    });
    await expect(p).rejects.toBeInstanceOf(SeedBatchError);
    const e = (await p.catch((x) => x)) as SeedBatchError;
    expect(e.table).toBe("general_questions");
    expect(e.insertedRows).toBe(2);
    expect(e.totalRows).toBe(6);
    expect(e.batchNo).toBe(2);
    expect(e.message).toContain("6 件のうち 2 件目まで");
    expect(e.message).toContain("Error code 524");
    expect(sends).toBe(1 + 4); // 1つ目の束1回 + 2つ目の束4回（はじめ + やり直し3回）
  });
});

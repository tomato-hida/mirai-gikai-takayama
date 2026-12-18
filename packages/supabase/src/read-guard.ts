/**
 * 高山市版: 公開側の読み取りで、「無い」と「読めなかった」を分ける（2026-12-19。運用 第2段階）
 *
 * supabase-js（postgrest-js 2.74）は、つながらない・時間切れ・5xx のときも投げずに `{ data: null, error }` を返す。
 * 公開側の読み取り（web/src/features/*\/server/repositories）の多くは、そのとき null や空の配列を返していて、
 * それを unstable_cache が「無い」として覚えていた（2026-12-19 2時40分〜54分の本番：議案の詳細503件が 404、
 * ヘッダーの会期の並びが欠けた。DB の中身は正しかった）。
 *
 * そこで、公開側の client（createPublicClient）の、読み取りの受け口1か所で次をする：
 *
 * 1. 時間切れ：1回の要求を READ_TIMEOUT_MS（5秒）で諦める。読み直しを合わせても、1つの読み取りは長くて約10秒（fetch を AbortController で切る）
 * 2. 短い読み直し：時間切れ・つながらない・一時の誤り（408・425・429・500・502〜504・520〜524）のときだけ、
 *    READ_RETRY_WAIT_MS あけて1回だけ読み直す（読み取り（GET・HEAD）だけ）
 * 3. 読めなかったら投げる：結果に誤りがあり、それが「無い」を表すもの（下の NOT_FOUND_CODES）でなければ、
 *    `DbReadError` を投げる。repositories の `if (error) return null` には届かない。
 *    unstable_cache は投げたものを覚えないので、次に開かれたときに読み直しになる
 *
 * 「無い」を表すもの（いままでどおり repositories に誤りとして渡す。repositories が null・空にする）：
 * - PGRST116：.single() で行が0（または2つ以上）
 * - 22P02：id の形が違う（でたらめな id の議案のページ）。行が無いのと同じに扱う
 * - 42P01・PGRST205：表が無い（テンプレートの、高山版で作っていない表）
 */

export const READ_TIMEOUT_MS = 5_000;
export const READ_RETRY_WAIT_MS = 300;
export const TRANSIENT_STATUS = new Set([408, 425, 429, 500, 502, 503, 504, 520, 521, 522, 523, 524]);
export const NOT_FOUND_CODES = new Set(["PGRST116", "22P02", "42P01", "PGRST205"]);

/** 公開側で DB を読めなかった（時間切れ・つながらない・5xx・認可の誤りなど）。鍵や URL は文に入れない */
export class DbReadError extends Error {
  readonly table: string;
  readonly status: number;
  readonly code: string;
  constructor(table: string, status: number, code: string, detail: string) {
    super(`DB を読めませんでした（${table}・${status || "応答なし"}${code ? `・${code}` : ""}）${detail ? `：${detail}` : ""}`);
    this.name = "DbReadError";
    this.table = table;
    this.status = status;
    this.code = code;
  }
}

export function isDbReadError(e: unknown): e is DbReadError {
  return e instanceof Error && e.name === "DbReadError";
}

type PgError = { code?: string | null; message?: string | null } | null | undefined;

/** 結果の誤りが「無い」を表すものか */
export function isNotFoundError(error: PgError): boolean {
  return !!error && NOT_FOUND_CODES.has(String(error.code ?? ""));
}

/** 誤りの文から、鍵や URL を外して短くする */
function safeDetail(message: string | null | undefined): string {
  return String(message ?? "")
    .replace(/https?:\/\/\S+/g, "<url>")
    .replace(/\b(sb_(publishable|secret)_|eyJ)[\w.-]+/g, "<key>")
    .slice(0, 160);
}

/** 1回の要求に時間切れを付け、一時の誤りなら1回だけ読み直す fetch */
export function guardedFetch(
  baseFetch: typeof fetch = fetch,
  opts: { timeoutMs?: number; retryWaitMs?: number; sleep?: (ms: number) => Promise<void> } = {}
): typeof fetch {
  const timeoutMs = opts.timeoutMs ?? READ_TIMEOUT_MS;
  const waitMs = opts.retryWaitMs ?? READ_RETRY_WAIT_MS;
  const sleep = opts.sleep ?? ((ms: number) => new Promise<void>((r) => setTimeout(r, ms)));

  const once = async (input: Parameters<typeof fetch>[0], init?: RequestInit) => {
    const ctrl = new AbortController();
    const timer = setTimeout(() => ctrl.abort(new Error(`時間切れ（${timeoutMs / 1000}秒）`)), timeoutMs);
    const outer = init?.signal;
    const onAbort = () => ctrl.abort(outer?.reason);
    if (outer) {
      if (outer.aborted) ctrl.abort(outer.reason);
      else outer.addEventListener("abort", onAbort, { once: true });
    }
    try {
      return await baseFetch(input, { ...init, signal: ctrl.signal });
    } finally {
      clearTimeout(timer);
      outer?.removeEventListener("abort", onAbort);
    }
  };

  return (async (input: Parameters<typeof fetch>[0], init?: RequestInit) => {
    const method = (init?.method ?? "GET").toUpperCase();
    if (method !== "GET" && method !== "HEAD") return once(input, init);
    try {
      const res = await once(input, init);
      if (!TRANSIENT_STATUS.has(res.status)) return res;
    } catch (e) {
      // 呼んだ側が止めたもの（signal）は、読み直さない
      if (init?.signal?.aborted) throw e;
    }
    await sleep(waitMs);
    return once(input, init);
  }) as typeof fetch;
}

type Result = { error: PgError; status?: number };

/** 結果を見て、読めなかったなら投げる（「無い」は、そのまま返す） */
export function throwIfUnreadable<R extends Result>(table: string, result: R): R {
  const { error } = result;
  if (!error || isNotFoundError(error)) return result;
  throw new DbReadError(table, result.status ?? 0, String(error.code ?? ""), safeDetail(error.message));
}

const WRAPPED = Symbol("readGuardWrapped");

/**
 * 問い合わせの組み立て（from(...).select(...).eq(...) …）を包み、最後の await（then）で結果を確かめる。
 * 組み立ての途中で返るものも包むので、どこで await しても同じに効く。
 */
function wrapBuilder<T extends object>(builder: T, table: string): T {
  if ((builder as Record<symbol, unknown>)[WRAPPED]) return builder;
  return new Proxy(builder, {
    get(target, prop, receiver) {
      if (prop === WRAPPED) return true;
      const value = Reflect.get(target, prop, receiver) as unknown;
      if (prop === "then" && typeof value === "function") {
        return (onfulfilled?: (v: unknown) => unknown, onrejected?: (e: unknown) => unknown) =>
          (value as (a: unknown, b?: unknown) => Promise<unknown>)
            .call(target, (r: Result) => throwIfUnreadable(table, r), undefined)
            .then(onfulfilled, onrejected);
      }
      if (typeof value !== "function") return value;
      return (...args: unknown[]) => {
        const out = (value as (...a: unknown[]) => unknown).apply(target, args);
        return out && typeof out === "object" && typeof (out as { then?: unknown }).then === "function"
          ? wrapBuilder(out as object, table)
          : out;
      };
    },
  });
}

/** client の from（と rpc）を包む */
export function guardClient<C extends object>(client: C): C {
  return new Proxy(client, {
    get(target, prop, receiver) {
      const value = Reflect.get(target, prop, receiver);
      if ((prop === "from" || prop === "rpc") && typeof value === "function") {
        return (name: string, ...rest: unknown[]) =>
          wrapBuilder((value as (...a: unknown[]) => object).call(target, name, ...rest), String(name));
      }
      return value;
    },
  });
}

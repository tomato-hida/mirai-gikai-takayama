/**
 * 高山市版: 公開側の読み取りの受け口（packages/supabase/src/read-guard.ts）の試し（2026-12-19。運用 第2段階）。
 * 本物の createPublicClient を使い、fetch だけを差しかえる。
 */
import {
  createPublicClient,
  DbReadError,
  isDbReadError,
} from "@mirai-gikai/supabase";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { guardedFetch } from "../../../packages/supabase/src/read-guard";

const ID = "d052cceb-0443-567c-bda8-ac7013b0d00a";

function json(status: number, body: unknown) {
  return new Response(JSON.stringify(body), {
    status,
    headers: { "Content-Type": "application/json" },
  });
}

let calls: string[] = [];
function stubFetch(...answers: Array<() => Response | Promise<Response>>) {
  calls = [];
  let i = 0;
  vi.stubGlobal(
    "fetch",
    vi.fn(async (input: RequestInfo | URL) => {
      calls.push(String(input));
      const a = answers[Math.min(i, answers.length - 1)];
      i++;
      return a();
    })
  );
}

beforeEach(() => {
  vi.stubEnv("SUPABASE_URL", "http://127.0.0.1:9");
  vi.stubEnv("NEXT_PUBLIC_SUPABASE_ANON_KEY", "test-anon-key");
});
afterEach(() => {
  vi.unstubAllGlobals();
  vi.unstubAllEnvs();
});

describe("「無い」は、いままでどおり誤りとして返す（投げない）", () => {
  it(".single() で行が0（PGRST116）なら、error を返す", async () => {
    stubFetch(() =>
      json(406, {
        code: "PGRST116",
        details: "The result contains 0 rows",
        hint: null,
        message: "JSON object requested, multiple (or no) rows returned",
      })
    );
    const { data, error } = await createPublicClient()
      .from("bills")
      .select("*")
      .eq("id", ID)
      .single();
    expect(data).toBeNull();
    expect(error?.code).toBe("PGRST116");
    expect(calls).toHaveLength(1);
  });

  it("id の形が違う（22P02）も、無いと同じに返す", async () => {
    stubFetch(() =>
      json(400, {
        code: "22P02",
        message: "invalid input syntax for type uuid",
      })
    );
    const { error } = await createPublicClient()
      .from("bills")
      .select("*")
      .eq("id", "x")
      .single();
    expect(error?.code).toBe("22P02");
  });

  it(".maybeSingle() で行が0なら、data は null で誤りなし", async () => {
    stubFetch(() => json(200, []));
    const { data, error } = await createPublicClient()
      .from("council_sessions")
      .select("*")
      .maybeSingle();
    expect(data).toBeNull();
    expect(error).toBeNull();
  });

  it("一覧で行が0なら、空の配列", async () => {
    stubFetch(() => json(200, []));
    const { data, error } = await createPublicClient()
      .from("council_sessions")
      .select("*")
      .order("start_date");
    expect(data).toEqual([]);
    expect(error).toBeNull();
  });
});

describe("「読めなかった」は DbReadError を投げる", () => {
  it("5xx が2回続けば投げる（読み直しは1回だけ）", async () => {
    stubFetch(() => json(503, { message: "upstream" }));
    const read = createPublicClient().from("bills").select("*").eq("id", ID);
    await expect(read).rejects.toBeInstanceOf(DbReadError);
    expect(calls).toHaveLength(2);
  });

  it("1回目が 5xx でも、読み直しで読めれば、そのまま返す", async () => {
    stubFetch(
      () => json(502, { message: "bad gateway" }),
      () => json(200, [{ id: ID }])
    );
    const { data } = await createPublicClient().from("bills").select("id");
    expect(data).toEqual([{ id: ID }]);
    expect(calls).toHaveLength(2);
  });

  it("つながらないときも、1回だけ読み直して投げる", async () => {
    stubFetch(() => {
      throw new TypeError("fetch failed");
    });
    const err = await createPublicClient()
      .from("council_sessions")
      .select("*")
      .then(
        () => null,
        (e: unknown) => e
      );
    expect(isDbReadError(err)).toBe(true);
    expect((err as DbReadError).table).toBe("council_sessions");
    expect(calls).toHaveLength(2);
  });

  it("認可の誤り（401）は読み直さずに投げる", async () => {
    stubFetch(() => json(401, { code: "PGRST301", message: "JWT invalid" }));
    await expect(
      createPublicClient().from("bills").select("*")
    ).rejects.toBeInstanceOf(DbReadError);
    expect(calls).toHaveLength(1);
  });

  it("数だけを読む（head）ときも投げる", async () => {
    stubFetch(() => new Response(null, { status: 500 }));
    await expect(
      createPublicClient()
        .from("bills")
        .select("id", { count: "exact", head: true })
    ).rejects.toBeInstanceOf(DbReadError);
  });

  it("誤りの文に、URL と鍵を入れない", async () => {
    stubFetch(() =>
      json(500, {
        message:
          "failed at http://example.invalid/rest/v1 with eyJhbGciOi.abc.def",
      })
    );
    const err = (await createPublicClient()
      .from("bills")
      .select("*")
      .then(
        () => null,
        (e: unknown) => e
      )) as DbReadError;
    expect(err.message).not.toContain("example.invalid");
    expect(err.message).not.toContain("eyJ");
    expect(err.message).not.toContain("127.0.0.1");
  });
});

describe("guardedFetch", () => {
  it("時間切れで諦め、1回だけ読み直す", async () => {
    let n = 0;
    const slow: typeof fetch = (_input, init) =>
      new Promise((_resolve, reject) => {
        n++;
        init?.signal?.addEventListener("abort", () =>
          reject(init.signal?.reason)
        );
      });
    const f = guardedFetch(slow, {
      timeoutMs: 20,
      retryWaitMs: 1,
    });
    await expect(f("http://x/rest/v1/bills")).rejects.toThrow("時間切れ");
    expect(n).toBe(2);
  });

  it("書き込み（POST）は読み直さない", async () => {
    let n = 0;
    const f = guardedFetch(async () => {
      n++;
      return new Response(null, { status: 503 });
    });
    const res = await f("http://x/rest/v1/bills", { method: "POST" });
    expect(res.status).toBe(503);
    expect(n).toBe(1);
  });
});

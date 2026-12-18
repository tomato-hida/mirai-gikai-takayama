/**
 * 高山市版: DB を読めないとき、サイトマップと /llms.txt は、欠けた中身を 200 で返さない（投げて 500 になる）。
 * 2026-12-19。運用 第2段階
 */
import { DbReadError } from "@mirai-gikai/supabase";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

vi.mock("server-only", () => ({}));
vi.mock("next/cache", () => ({
  unstable_cache: (fn: (...a: unknown[]) => unknown) => fn,
}));

beforeEach(() => {
  vi.stubEnv("SUPABASE_URL", "http://127.0.0.1:9");
  vi.stubEnv("NEXT_PUBLIC_SUPABASE_URL", "http://127.0.0.1:9");
  vi.stubEnv("NEXT_PUBLIC_SUPABASE_ANON_KEY", "test-anon-key");
  vi.stubGlobal(
    "fetch",
    vi.fn(async () => new Response('{"message":"x"}', { status: 503 }))
  );
});
afterEach(() => {
  vi.unstubAllGlobals();
  vi.unstubAllEnvs();
});

describe("読めないときのサイトマップと /llms.txt", () => {
  it("サイトマップは投げる（空のサイトマップを返さない）", async () => {
    const { default: sitemap } = await import("./sitemap");
    await expect(sitemap()).rejects.toBeInstanceOf(DbReadError);
  });

  it("/llms.txt は投げる（欠けた文を返さない）", async () => {
    const { GET } = await import("./llms.txt/route");
    await expect(GET()).rejects.toBeInstanceOf(DbReadError);
  });
});

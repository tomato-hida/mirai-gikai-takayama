/**
 * 高山市版: 覚える時間（運用 第3段階、2026-12-19）
 */
import { readdirSync, readFileSync, statSync } from "node:fs";
import path from "node:path";
import { describe, expect, it, vi } from "vitest";
import { DATA_CACHE_REVALIDATE_SECONDS } from "./cache-tags";

const features = path.resolve(__dirname, "../features");

function loaderFiles(dir: string): string[] {
  return readdirSync(dir).flatMap((n) => {
    const p = path.join(dir, n);
    if (statSync(p).isDirectory()) return loaderFiles(p);
    return /server[\\/]loaders[\\/].*\.ts$/.test(p) && !p.endsWith(".test.ts")
      ? [p]
      : [];
  });
}

describe("覚える時間", () => {
  it("30日", () => {
    expect(DATA_CACHE_REVALIDATE_SECONDS).toBe(30 * 24 * 60 * 60);
  });

  it("公開側の覚える関数は、どれも30日の定数を使う（インタビューの設定のほか）", () => {
    const files = loaderFiles(features).filter((f) =>
      readFileSync(f, "utf-8").includes("unstable_cache(")
    );
    expect(files.length).toBeGreaterThan(20);
    const short = files.filter((f) => {
      const s = readFileSync(f, "utf-8");
      return (
        /revalidate:\s*\d/.test(s) &&
        // インタビュー（いまは止めている）の2つには触らない（運用 第3段階の指示）
        !f.endsWith("get-interview-config-admin.ts") &&
        !f.endsWith("get-interview-config.ts")
      );
    });
    expect(short.map((f) => path.relative(features, f))).toEqual([]);
  });
});

describe("日付で中身が変わる読み取りは、日付を鍵に入れる", () => {
  it("getCurrentCouncilSession は、その日の日付の字で覚える", async () => {
    const seen: unknown[][] = [];
    vi.resetModules();
    vi.doMock("next/cache", () => ({
      unstable_cache:
        (
          fn: (...a: unknown[]) => unknown,
          keyParts: string[],
          opts: { revalidate: number }
        ) =>
        (...a: unknown[]) => {
          seen.push([keyParts, opts.revalidate, ...a]);
          return fn(...a);
        },
    }));
    vi.doMock(
      "@/features/council-sessions/server/repositories/council-session-repository",
      () => ({ findCurrentCouncilSession: async () => null })
    );
    const { getCurrentCouncilSession } = await import(
      "@/features/council-sessions/server/loaders/get-current-council-session"
    );
    await getCurrentCouncilSession(new Date(2026, 11, 19, 23, 59));
    await getCurrentCouncilSession(new Date(2026, 11, 20, 0, 1));
    expect(seen).toEqual([
      [
        ["current-council-session"],
        DATA_CACHE_REVALIDATE_SECONDS,
        "2026-12-19",
      ],
      [
        ["current-council-session"],
        DATA_CACHE_REVALIDATE_SECONDS,
        "2026-12-20",
      ],
    ]);
    vi.doUnmock("next/cache");
    vi.doUnmock(
      "@/features/council-sessions/server/repositories/council-session-repository"
    );
  });
});

import { afterEach, describe, expect, it, vi } from "vitest";
import {
  buildMaintenanceResponse,
  isMaintenanceExempt,
  isMaintenanceMode,
} from "./maintenance";

describe("isMaintenanceMode", () => {
  it("on のときだけメンテナンス中", () => {
    expect(isMaintenanceMode("on")).toBe(true);
    for (const v of [undefined, "", "off", "ON", "true", "1"]) {
      expect(isMaintenanceMode(v)).toBe(false);
    }
  });
});

describe("isMaintenanceExempt", () => {
  it("/api/revalidate だけ通す", () => {
    expect(isMaintenanceExempt("/api/revalidate")).toBe(true);
    for (const p of [
      "/",
      "/llms.txt",
      "/sitemap.xml",
      "/bills/x",
      "/api/chat",
      "/api/revalidated",
    ]) {
      expect(isMaintenanceExempt(p)).toBe(false);
    }
  });
});

describe("buildMaintenanceResponse", () => {
  it("ページは 503・Retry-After: 600 で、2行だけの HTML", async () => {
    const res = buildMaintenanceResponse("/bills/abc");
    expect(res.status).toBe(503);
    expect(res.headers.get("Retry-After")).toBe("600");
    expect(res.headers.get("Content-Type")).toContain("text/html");
    const body = await res.text();
    const texts = [...body.matchAll(/<p>(.*?)<\/p>/g)].map((m) => m[1]);
    expect(texts).toEqual([
      "ただいま、データを入れ替えています。",
      "10分ほどあとに、もう一度開いてください。",
    ]);
  });

  it("/llms.txt は同じ2行を文字（text/plain）で返す", async () => {
    const res = buildMaintenanceResponse("/llms.txt");
    expect(res.status).toBe(503);
    expect(res.headers.get("Retry-After")).toBe("600");
    expect(res.headers.get("Content-Type")).toContain("text/plain");
    expect(await res.text()).toBe(
      "ただいま、データを入れ替えています。\n10分ほどあとに、もう一度開いてください。\n"
    );
  });
});

describe("middleware とメンテナンス", () => {
  afterEach(() => {
    vi.unstubAllEnvs();
    vi.resetModules();
    vi.doUnmock("./supabase/middleware");
  });

  async function load() {
    // DB（Supabase）に触ったら落ちるようにしておく
    vi.doMock("./supabase/middleware", () => ({
      updateSupabaseSession: () => {
        throw new Error("DB を読んだ");
      },
    }));
    const { middleware } = await import("../middleware");
    const { NextRequest } = await import("next/server");
    return (path: string) =>
      middleware(new NextRequest(new URL(path, "http://localhost:3002")));
  }

  it("on のとき、DB を読まずに 503 を返す（/llms.txt・サイトマップも）", async () => {
    vi.stubEnv("MAINTENANCE_MODE", "on");
    const run = await load();
    for (const p of ["/", "/bills/abc", "/llms.txt", "/sitemap.xml"]) {
      const res = await run(p);
      expect(res.status).toBe(503);
      expect(res.headers.get("Retry-After")).toBe("600");
    }
  });

  it("on のときも /api/revalidate は通す（ここから先はいつもの処理）", async () => {
    vi.stubEnv("MAINTENANCE_MODE", "on");
    const run = await load();
    await expect(run("/api/revalidate")).rejects.toThrow("DB を読んだ");
  });

  it("無いときは、いつもの処理に進む", async () => {
    vi.stubEnv("MAINTENANCE_MODE", "");
    const run = await load();
    await expect(run("/")).rejects.toThrow("DB を読んだ");
  });
});

import { describe, expect, it } from "vitest";
import { buildSitemap, type SitemapInput } from "./build-sitemap";

const T1 = "2026-12-01T00:00:00+00:00";
const T2 = "2026-12-05T00:00:00+00:00";
const T3 = "2026-12-09T00:00:00+00:00";

function input(over: Partial<SitemapInput> = {}): SitemapInput {
  return {
    baseUrl: "https://example.jp/",
    lastUpdated: { year: 2026, month: 12, day: 9 },
    sessions: [
      { id: "s1", slug: "reiwa8-09-teireikai", updated_at: T1 },
      // 議案だけの臨時会（一般質問・委員会の審査は無い）
      { id: "s2", slug: "reiwa8-05-rinjikai", updated_at: T1 },
      // 中身が何も無い会期
      { id: "s3", slug: "reiwa9-03-teireikai", updated_at: T1 },
    ],
    bills: [
      {
        id: "b1",
        council_session_id: "s1",
        publish_status: "published",
        updated_at: T1,
      },
      {
        id: "b2",
        council_session_id: "s2",
        publish_status: "published",
        updated_at: T1,
      },
      {
        id: "b3",
        council_session_id: "s1",
        publish_status: "draft",
        updated_at: T1,
      },
      {
        id: "b4",
        council_session_id: "s3",
        publish_status: "coming_soon",
        updated_at: T1,
      },
    ],
    billContents: [
      { bill_id: "b1", updated_at: T2 },
      { bill_id: "b3", updated_at: T3 },
    ],
    questions: [
      {
        id: "q1",
        council_session_id: "s1",
        publish_status: "published",
        updated_at: T2,
      },
      {
        id: "q2",
        council_session_id: "s1",
        publish_status: "draft",
        updated_at: T2,
      },
      {
        id: "q3",
        council_session_id: "s3",
        publish_status: "draft",
        updated_at: T2,
      },
    ],
    committeeReviews: [
      { bill_id: "b1", updated_at: T3 },
      // published でない議案の審査（匿名では読めないはずだが、来ても入れない）
      { bill_id: "b4", updated_at: T3 },
    ],
    ...over,
  };
}

const urls = (i: SitemapInput) => buildSitemap(i).map((e) => e.url);

describe("buildSitemap", () => {
  it("入れるページが入る（もとの URL の末尾の / は1つにまとめる）", () => {
    expect(urls(input())).toEqual([
      "https://example.jp/",
      "https://example.jp/sessions",
      "https://example.jp/sessions/reiwa8-09-teireikai/bills",
      "https://example.jp/sessions/reiwa8-09-teireikai/questions",
      "https://example.jp/sessions/reiwa8-09-teireikai/committee-reviews",
      "https://example.jp/sessions/reiwa8-05-rinjikai/bills",
      "https://example.jp/bills/b1",
      "https://example.jp/bills/b2",
      "https://example.jp/questions/q1",
      "https://example.jp/for-ai-readers",
      "https://example.jp/faq",
      "https://example.jp/terms",
      "https://example.jp/privacy",
    ]);
  });

  it("published でないもの・中身の無い会期の一覧・入れないページは入らない", () => {
    const all = urls(input()).join("\n");
    for (const ng of [
      "/bills/b3",
      "/bills/b4",
      "/questions/q2",
      "/questions/q3",
      "reiwa9-03-teireikai",
      "reiwa8-05-rinjikai/questions",
      "reiwa8-05-rinjikai/committee-reviews",
      "/preview",
      "/dev",
      "/api",
      "/search",
      "/committees",
      "/press-conferences",
      "/report",
    ]) {
      expect(all).not.toContain(ng);
    }
    for (const redirectOnly of ["/bills", "/questions", "/committee-reviews"]) {
      expect(urls(input())).not.toContain(`https://example.jp${redirectOnly}`);
    }
  });

  it("日付：議案は議案・中身・委員会の審査のいちばん新しい updated_at、DB に無いページはデータの最終更新日", () => {
    const map = new Map(
      buildSitemap(input()).map((e) => [e.url, e.lastModified])
    );
    expect(map.get("https://example.jp/bills/b1")).toBe(T3);
    expect(map.get("https://example.jp/bills/b2")).toBe(T1);
    expect(map.get("https://example.jp/questions/q1")).toBe(T2);
    expect(
      map.get("https://example.jp/sessions/reiwa8-09-teireikai/bills")
    ).toBe(T3);
    expect(
      map.get("https://example.jp/sessions/reiwa8-09-teireikai/questions")
    ).toBe(T2);
    expect(map.get("https://example.jp/")).toBe("2026-12-09");
    expect(map.get("https://example.jp/privacy")).toBe("2026-12-09");
  });

  it("最終更新日が無いときは、DB に無いページに日付を付けない", () => {
    const home = buildSitemap(input({ lastUpdated: null }))[0];
    expect(home).toEqual({ url: "https://example.jp/" });
  });
});

describe("buildSitemap（高山市版: 市長の答弁。2026-12-29）", () => {
  it("DB にある会期だけ、/mayor と会期のページを「AI で読む方へ」の前に入れる", () => {
    const i = input();
    const slug = i.sessions.find((s) => s.slug)?.slug ?? "";
    const urls = buildSitemap(
      input({ mayorSlugs: [slug, "db-ni-nai-kaiki"] })
    ).map((e) => e.url);
    const at = urls.indexOf("https://example.jp/mayor");
    expect(at).toBeGreaterThan(0);
    expect(urls.slice(at, at + 3)).toEqual([
      "https://example.jp/mayor",
      `https://example.jp/mayor/${slug}`,
      "https://example.jp/for-ai-readers",
    ]);
  });

  it("無ければ /mayor も入れない（前と同じ）", () => {
    expect(buildSitemap(input()).some((e) => e.url.includes("/mayor"))).toBe(
      false
    );
  });
});

describe("buildSitemap（高山市版: 議員。2026-12-19）", () => {
  it("議員の一覧と議員のページ（氏名は符号化した形）を、一般質問のあと・「AI で読む方へ」の前に入れる", () => {
    const urls = buildSitemap(
      input({ memberNames: ["丸山純平", "水野千惠子"] })
    ).map((e) => e.url);
    const at = urls.indexOf("https://example.jp/members");
    expect(at).toBeGreaterThan(0);
    expect(urls.slice(at, at + 4)).toEqual([
      "https://example.jp/members",
      `https://example.jp/members/${encodeURIComponent("丸山純平")}`,
      `https://example.jp/members/${encodeURIComponent("水野千惠子")}`,
      "https://example.jp/for-ai-readers",
    ]);
    expect(urls.every((u) => /^[\x21-\x7e]+$/.test(u))).toBe(true);
  });

  it("議員が無ければ /members も入れない（前と同じ）", () => {
    expect(buildSitemap(input()).some((e) => e.url.includes("/members"))).toBe(
      false
    );
  });
});

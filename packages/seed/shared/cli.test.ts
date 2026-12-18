import { describe, expect, it } from "vitest";
import { type PlanSeed, UsageError, parseSeedArgs, planDiff, stableJson, targetOf, unknownSlugs } from "./cli";

describe("targetOf（向き先の判定）", () => {
  it("手元の名前だけが local", () => {
    expect(targetOf("http://127.0.0.1:54421")).toBe("local");
    expect(targetOf("http://localhost:54421")).toBe("local");
    expect(targetOf("http://[::1]:54421")).toBe("local");
  });
  it("クラウドと、分からないものは cloud", () => {
    expect(targetOf("https://abcdefgh.supabase.co")).toBe("cloud");
    expect(targetOf("https://localhost.example.com")).toBe("cloud");
    expect(targetOf(undefined)).toBe("cloud");
    expect(targetOf("")).toBe("cloud");
  });
});

describe("parseSeedArgs（打ち方）", () => {
  it("手元は、何も書かなければ --all", () => {
    expect(parseSeedArgs([], "local")).toEqual({ kind: "all" });
  });
  it("クラウドで何も書かなければ、止まる（打ち方を出す）", () => {
    expect(() => parseSeedArgs([], "cloud")).toThrow(UsageError);
    expect(() => parseSeedArgs([], "cloud")).toThrow(/pnpm seed --sessions/);
    // pnpm が付ける「--」だけでも同じ
    expect(() => parseSeedArgs(["--"], "cloud")).toThrow(UsageError);
  });
  it("クラウドでも、書けば通る", () => {
    expect(parseSeedArgs(["--all"], "cloud")).toEqual({ kind: "all" });
    expect(parseSeedArgs(["--sessions", "a,b"], "cloud")).toEqual({ kind: "sessions", slugs: ["a", "b"] });
  });
  it("--sessions はコンマで並べる・何度か書く・= でつなぐ。重なりは1つに", () => {
    expect(parseSeedArgs(["--sessions", "a, b", "--sessions=c", "--sessions", "a"], "local")).toEqual({
      kind: "sessions",
      slugs: ["a", "b", "c"],
    });
  });
  it("書き方の誤りは止まる", () => {
    expect(() => parseSeedArgs(["--all", "--sessions", "a"], "local")).toThrow(/一緒に/);
    expect(() => parseSeedArgs(["--sessions"], "local")).toThrow(/slug がありません/);
    expect(() => parseSeedArgs(["--sessions", "--all"], "local")).toThrow(/slug がありません/);
    expect(() => parseSeedArgs(["--session", "a"], "local")).toThrow(/知らない引数/);
  });
});

describe("unknownSlugs", () => {
  it("生成物に無い slug を出す", () => {
    expect(unknownSlugs(["a", "x", "b"], ["a", "b"])).toEqual(["x"]);
  });
});

describe("stableJson", () => {
  it("キーの並びが違っても同じ", () => {
    expect(stableJson({ a: 1, b: { c: [1, { d: 2, e: 3 }] } })).toBe(stableJson({ b: { c: [1, { e: 3, d: 2 }] }, a: 1 }));
    expect(stableJson({ a: [1, 2] })).not.toBe(stableJson({ a: [2, 1] }));
  });
});

const base = (): PlanSeed => ({
  sessions: [
    { slug: "s1", name: "会期1" },
    { slug: "s2", name: "会期2" },
  ],
  tags: [{ label: "条例", description: "x" }],
  bills: [
    { id: "b1", session_slug: "s1", name: "議案1" },
    { id: "b2", session_slug: "s2", name: "議案2" },
  ],
  generalQuestions: [{ id: "q1", session_slug: "s2", summary: "問い" }],
  committeeReviews: [{ session_slug: "s1", bill_number: "議第1号", committee_name: "総務環境委員会", n: 1 }],
});

describe("planDiff（どの会期を指すか）", () => {
  it("同じなら何も出ない", () => {
    expect(planDiff(base(), base())).toEqual({ added: [], changed: [], needAll: [], addedTags: [] });
  });
  it("新しい会期は added", () => {
    const to = base();
    to.sessions.push({ slug: "s3", name: "会期3" });
    to.bills.push({ id: "b3", session_slug: "s3", name: "議案3" });
    expect(planDiff(base(), to).added).toEqual(["s3"]);
    expect(planDiff(base(), to).changed).toEqual([]);
  });
  it("議案・一般質問・審査の違い、増減、会期の行の違いは changed", () => {
    const to = base();
    to.committeeReviews[0].n = 2;
    to.generalQuestions = [];
    to.sessions[0].name = "会期1（直した）";
    const p = planDiff(base(), to);
    expect(p.changed.map((c) => c.slug)).toEqual(["s1", "s2"]);
    expect(p.changed[0].what).toEqual(["会期の行（名前・日付など）", "委員会の審査（違う 1）"]);
    expect(p.changed[1].what).toEqual(["一般質問（減った 1）"]);
  });
  it("会期が消えた・slug が変わった・タグの中身が変わったら needAll", () => {
    const to = base();
    to.sessions[1].slug = "s2b";
    for (const x of [...to.bills, ...to.generalQuestions]) if (x.session_slug === "s2") x.session_slug = "s2b";
    to.tags[0].description = "y";
    const p = planDiff(base(), to);
    expect(p.needAll.length).toBe(2);
    expect(p.needAll[0]).toMatch(/s2/);
    expect(p.needAll[1]).toMatch(/タグ「条例」の中身/);
  });
  it("足したタグは addedTags（--sessions で足せる）", () => {
    const to = base();
    to.tags.push({ label: "請願", description: "z" });
    expect(planDiff(base(), to)).toMatchObject({ addedTags: ["請願"], needAll: [] });
  });
});

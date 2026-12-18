import { describe, expect, it } from "vitest";
import { takayamaSeed } from "../main/takayama-data.generated";
import { reviewIdOf, sessionIdOf, tagIdOf } from "./ids";
import { KEY_OF, buildSessionRows, countUpserts, surplusRows } from "./rows";

const sessionIds = new Map(takayamaSeed.sessions.map((s) => [s.slug, sessionIdOf(s.slug)]));
const tagIds = new Map(takayamaSeed.tags.map((t) => [t.label, tagIdOf(t.label)]));

describe("buildSessionRows（会期の切り出し）", () => {
  it("全部の会期を組み立てると、生成物の件数と同じ", () => {
    const per = buildSessionRows(takayamaSeed, sessionIds, tagIds);
    expect(per.length).toBe(takayamaSeed.sessions.length);
    expect(per.flatMap((p) => p.bills).length).toBe(takayamaSeed.bills.length);
    expect(per.flatMap((p) => p.contents).length).toBe(takayamaSeed.bills.length * 2);
    expect(per.flatMap((p) => p.billTags).length).toBe(takayamaSeed.bills.length);
    expect(per.flatMap((p) => p.questions).length).toBe(takayamaSeed.generalQuestions.length);
    expect(per.flatMap((p) => p.reviews).length).toBe(takayamaSeed.committeeReviews.length);
  });

  it("指した会期の行だけを、その会期の id で組み立てる", () => {
    const slug = "reiwa5-06-teireikai";
    const [p, ...rest] = buildSessionRows(takayamaSeed, sessionIds, tagIds, [slug]);
    expect(rest).toEqual([]);
    expect(p.slug).toBe(slug);
    expect(p.session.id).toBe(sessionIdOf(slug));
    expect(p.bills.length).toBe(takayamaSeed.bills.filter((b) => b.session_slug === slug).length);
    expect(p.bills.every((b) => b.council_session_id === sessionIdOf(slug))).toBe(true);
    expect(p.questions.length).toBe(takayamaSeed.generalQuestions.filter((q) => q.session_slug === slug).length);
    expect(p.questions.every((q) => q.council_session_id === sessionIdOf(slug))).toBe(true);
    expect(p.questions.every((q) => !("session_slug" in q))).toBe(true);
    const billIds = new Set(p.bills.map((b) => b.id));
    expect(p.contents.every((c) => billIds.has(c.bill_id))).toBe(true);
    expect(p.reviews.length).toBe(takayamaSeed.committeeReviews.filter((r) => r.session_slug === slug).length);
    for (const r of p.reviews) {
      expect(billIds.has(r.bill_id)).toBe(true);
      expect(r.id).toBe(reviewIdOf(r.bill_id, r.committee_name));
      expect("session_slug" in r || "bill_number" in r).toBe(false);
    }
  });

  it("議案と一般質問の id は生成物の値のまま（URL が変わらない）", () => {
    const per = buildSessionRows(takayamaSeed, sessionIds, tagIds);
    expect(per.flatMap((p) => p.bills.map((b) => b.id))).toEqual(
      takayamaSeed.sessions.flatMap((s) => takayamaSeed.bills.filter((b) => b.session_slug === s.slug).map((b) => b.id))
    );
    expect(new Set(per.flatMap((p) => p.questions.map((q) => q.id)))).toEqual(
      new Set(takayamaSeed.generalQuestions.map((q) => q.id))
    );
  });

  it("DB にある会期の id（slug で引いたもの）を渡せば、その id を使う", () => {
    const ids = new Map(sessionIds);
    ids.set("reiwa5-05-rinjikai", "11111111-1111-4111-8111-111111111111");
    const [p] = buildSessionRows(takayamaSeed, ids, tagIds, ["reiwa5-05-rinjikai"]);
    expect(p.session.id).toBe("11111111-1111-4111-8111-111111111111");
    expect(p.bills.every((b) => b.council_session_id === "11111111-1111-4111-8111-111111111111")).toBe(true);
  });

  it("タグが引けなければ止まる", () => {
    expect(() => buildSessionRows(takayamaSeed, sessionIds, new Map(), ["reiwa5-05-rinjikai"])).toThrow(/Tag not found/);
  });
});

describe("surplusRows（余った行の割り出し）", () => {
  it("入れる行に無い行だけが余り。一意の組が重なるものは before（上書きの前に消す）", () => {
    const existing = [
      { id: "old-1", bill_id: "b1", committee_name: "総務環境委員会" }, // 古い id で、同じ組の新しい行がある → before
      { id: "new-2", bill_id: "b2", committee_name: "福祉文教委員会" }, // 残る
      { id: "old-3", bill_id: "b3", committee_name: "産業建設委員会" }, // 生成物から無くなった → after
    ];
    const wanted = [
      { id: "new-1", bill_id: "b1", committee_name: "総務環境委員会" },
      { id: "new-2", bill_id: "b2", committee_name: "福祉文教委員会" },
    ];
    const s = surplusRows(existing, wanted, (r) => r.id, KEY_OF.bill_committee_reviews, {
      existing: (r) => `${r.bill_id}|${r.committee_name}`,
      wanted: (r) => `${r.bill_id}|${r.committee_name}`,
    });
    expect(s.before.map((r) => r.id)).toEqual(["old-1"]);
    expect(s.after.map((r) => r.id)).toEqual(["old-3"]);
  });

  it("本文はキー（議案と難易度）で比べる", () => {
    const existing = [
      { id: "c1", bill_id: "b1", difficulty_level: "normal" },
      { id: "c2", bill_id: "b1", difficulty_level: "hard" },
      { id: "c3", bill_id: "b9", difficulty_level: "normal" },
    ];
    const wanted = [
      { bill_id: "b1", difficulty_level: "normal" as const },
      { bill_id: "b1", difficulty_level: "hard" as const },
    ];
    const s = surplusRows(existing, wanted, (r) => `${r.bill_id}|${r.difficulty_level}`, KEY_OF.bill_contents);
    expect(s.before).toEqual([]);
    expect(s.after.map((r) => r.id)).toEqual(["c3"]);
  });

  it("同じなら余りは無い", () => {
    const rows = [{ id: "a" }, { id: "b" }];
    expect(surplusRows(rows, rows, (r) => r.id, KEY_OF.bills)).toEqual({ before: [], after: [] });
  });
});

describe("countUpserts", () => {
  it("DB にある鍵は上書き、無い鍵は足す", () => {
    expect(countUpserts([{ id: "a" }, { id: "b" }, { id: "c" }], new Set(["a", "c", "z"]), KEY_OF.bills)).toEqual({
      added: 1,
      overwritten: 2,
    });
  });
});

import { describe, expect, it, vi } from "vitest";

vi.mock("server-only", () => ({}));

import { mayorData } from "../server/mayor-answers.generated";
import {
  answerLabel,
  committeeLine,
  committeeQuestion,
  exchangeBillId,
  hasMayorPage,
  MAYOR_NOTES,
  MAYOR_TITLE,
  mayorIntro,
  mayorPageSlugs,
  missingLines,
  nameSessions,
  questionHeading,
  questionLine,
  reviewDatesLabel,
} from "./mayor";

const all = nameSessions(
  mayorData,
  mayorData.sessions.map((s) => ({ slug: s.slug, name: `会期${s.slug}` }))
);
const by = (slug: string) => {
  const s = all.find((x) => x.slug === slug);
  if (!s) throw new Error(slug);
  return s;
};

describe("市長の答弁の索引", () => {
  it("一般質問276・委員会104。並んでいる答弁の数とも合う", () => {
    let q = 0;
    let c = 0;
    for (const s of mayorData.sessions) {
      const nq = s.questions
        .flatMap((x) => x.topics)
        .reduce((n, t) => n + t.answers.length, 0);
      const nc = s.reviews
        .flatMap((r) => r.exchanges)
        .reduce((n, e) => n + e.answers.length, 0);
      expect([s.slug, nq, nc]).toEqual([
        s.slug,
        s.question_answers,
        s.committee_answers,
      ]);
      q += nq;
      c += nc;
    }
    expect([q, c]).toEqual([276, 104]);
  });

  it("画面の並びの鍵が重ならない（同じ質問の題・同じまとまりの要約）", () => {
    const unique = (xs: string[]) => expect(new Set(xs).size).toBe(xs.length);
    for (const s of mayorData.sessions) {
      for (const q of s.questions) {
        unique(q.topics.map((t) => t.title));
        for (const t of q.topics) unique(t.answers.map((a) => a.summary));
      }
      unique(s.reviews.map((r) => `${r.committee}-${r.bills[0].id}`));
      for (const r of s.reviews) {
        unique(r.exchanges.map((e) => `${e.questioner}-${e.question}`));
        for (const e of r.exchanges) unique(e.answers);
      }
    }
  });
});

describe("委員会の問いと、ほかの答弁", () => {
  const exchanges = mayorData.sessions.flatMap((s) =>
    s.reviews.flatMap((r) => r.exchanges.map((e) => ({ e, r })))
  );

  it("委員会の答弁の全部に、委員の名前と問いがある", () => {
    expect(exchanges).toHaveLength(104);
    for (const { e } of exchanges) {
      const q = committeeQuestion(e);
      expect(q.text.length).toBeGreaterThan(0);
      expect(q.questioner).toMatch(/.+(委員|副委員長|委員長)$/);
    }
  });

  it("同じ問いにほかの人も答えた印は、一般質問43・委員会28", () => {
    const q = mayorData.sessions
      .flatMap((s) => s.questions)
      .flatMap((x) => x.topics)
      .flatMap((t) => t.answers);
    expect(q.filter((a) => a.others)).toHaveLength(43);
    expect(exchanges.filter(({ e }) => e.others)).toHaveLength(28);
  });

  const base = {
    questioner: "甲",
    questioner_title: "委員" as const,
    question: "問い",
    question_is_quote: false,
    answers: ["答え"],
    others: true,
  };
  const bills = [
    { id: "a", number: "議第1号" },
    { id: "b", number: "議第2号" },
  ];

  it("記録の字のままの問いは「」で囲む。札は議案のページと同じ字", () => {
    expect(committeeQuestion(base)).toEqual({
      text: "問い",
      questioner: "甲委員",
      committee: null,
      about: null,
    });
    expect(
      committeeQuestion({
        ...base,
        question_is_quote: true,
        questioner_committee: "産業建設委員会",
        about_bills: { bills: ["議第2号"], labels: { 議第2号: "乙" } },
      })
    ).toEqual({
      text: "「問い」",
      questioner: "甲委員",
      committee: "産業建設委員会",
      about: "議第2号（乙）についての問い",
    });
  });

  it("リンクの先は、札のある議案。無ければまとまりの1つ目", () => {
    expect(exchangeBillId(bills, base)).toBe("a");
    expect(
      exchangeBillId(bills, {
        ...base,
        about_bills: { bills: ["議第2号"], labels: {} },
      })
    ).toBe("b");
  });
});

describe("会期の一覧の字", () => {
  it("確かめた0・一部だけ・まだ・無い を、別の字にする", () => {
    expect(questionLine(by("reiwa8-09-teireikai"))).toBe("一般質問の答弁 27");
    expect(committeeLine(by("reiwa8-03-teireikai"))).toBe("委員会の答弁 13");
    expect(committeeLine(by("reiwa8-06-teireikai"))).toBe(
      "委員会の答弁 0（委員会に付託された議案の審査は全部入っています。その記録に、市長の答弁はありません）"
    );
    // 一部だけの会期は「0」と書かない
    expect(committeeLine(by("reiwa8-09-teireikai"))).toBe(
      "委員会の答弁：一部だけ入っています（委員会に付託された議案19件のうち、審査が入っているのは1件です。その記録に、市長の答弁はありません）"
    );
    expect(questionLine(by("reiwa8-12-teireikai"))).toBe(
      "一般質問の答弁：まだ入っていません（入っているのは通告だけです）"
    );
    expect(committeeLine(by("reiwa8-12-teireikai"))).toBe(
      "委員会の答弁：まだ入っていません"
    );
    expect(questionLine(by("reiwa8-01-rinjikai"))).toBe(
      "一般質問：このサイトに通告が入っていない会期です"
    );
    expect(committeeLine(by("reiwa8-01-rinjikai"))).toBe(
      "委員会：委員会に付託された議案が無い会期です"
    );
  });

  it("一部だけで市長の答弁がある会期は、数と、一部だけであることを出す", () => {
    expect(
      committeeLine({
        committee_state: "partial",
        committee_answers: 3,
        referred_bills: 10,
        reviewed_bills: 4,
      })
    ).toBe(
      "委員会の答弁 3（一部だけ入っています。委員会に付託された議案10件のうち、審査が入っているのは4件です）"
    );
  });

  it("ページがあるのは、市長の答弁がある14会期", () => {
    expect(mayorPageSlugs(mayorData)).toHaveLength(14);
    expect(hasMayorPage(by("reiwa8-12-teireikai"))).toBe(false);
    expect(hasMayorPage(by("reiwa8-09-teireikai"))).toBe(true);
  });

  it("DB に無い会期は出さない。並びは新しい順のまま", () => {
    const some = nameSessions(mayorData, [
      { slug: "reiwa5-06-teireikai", name: "A" },
      { slug: "reiwa8-03-teireikai", name: "B" },
      { slug: null, name: "C" },
    ]);
    expect(some.map((s) => s.name)).toEqual(["B", "A"]);
  });
});

describe("頭の文と、入っていないもの", () => {
  it("期間と数を、データから入れる", () => {
    expect(mayorIntro(all)[1]).toBe(
      "会期reiwa5-06-teireikaiから会期reiwa8-09-teireikaiまでの記録にある答弁です。入っているのは、一般質問の答弁276、委員会の答弁104です。"
    );
    expect(mayorIntro([])).toHaveLength(1);
  });

  it("まだの会期・一部だけの会期・あいさつや説明", () => {
    const lines = missingLines(all);
    expect(lines).toHaveLength(4);
    expect(lines[0]).toBe(
      "会期reiwa8-12-teireikaiの答弁は、まだ入っていません。"
    );
    expect(lines[1]).toContain("議案19件のうち1件");
    expect(lines[2]).toContain("あいさつ");
  });

  it("比べる字・氏名を書かない", () => {
    const text = [
      MAYOR_TITLE,
      ...MAYOR_NOTES,
      ...mayorIntro(all),
      ...missingLines(all),
      ...all.flatMap((s) => [questionLine(s), committeeLine(s)]),
    ].join("\n");
    expect(text).not.toMatch(/多い|少ない|増え|減っ|最も|いちばん|順位|田中/);
  });
});

describe("会期のページの字", () => {
  it("質問の見出し・審査の日・役職", () => {
    expect(
      questionHeading({ questioner: "丸山純平", date: "2026-09-14", order: 2 })
    ).toBe("丸山純平議員の一般質問（令和8年9月14日・2番目）");
    expect(reviewDatesLabel(["2026-03-16", "2026-03-17"])).toBe(
      "令和8年3月16日、令和8年3月17日の審査"
    );
    expect(answerLabel(false)).toBe("市長");
    expect(answerLabel(true)).toBe("市長（再質問への答弁）");
  });
});

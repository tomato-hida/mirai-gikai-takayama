import { describe, expect, it } from "vitest";
import {
  buildMemberListRows,
  buildMemberPage,
  committeePeriodLabel,
  currentParty,
  currentRole,
  discussionOnlyLabel,
  membersIntro,
  partyRosterNote,
  resignedLabel,
  findMember,
  memberNotes,
  MEMBER_NOTES,
  MEMBER_ROLE_NOTE,
  missingReviewNote,
  partyLabel,
  periodLabel,
  reviewBillIds,
  reviewCounts,
  topicTitlesOf,
} from "./members";
import { membersData } from "./members-data.generated";
import type { MemberEntry, MembersData } from "./types";

const member: MemberEntry = {
  seat: 19,
  name: "倉田博之",
  resigned_on: null,
  party: "創政クラブ",
  parties: [
    {
      party: "創政・改革クラブ",
      sessions: ["reiwa5-06-teireikai", "reiwa7-03-teireikai"],
    },
    { party: "創政クラブ", sessions: ["reiwa8-12-teireikai"] },
  ],
  presiding: [],
  committees: [
    {
      from: "2023-05-11",
      until: "2024-05-13",
      committee: "福祉文教委員会",
      role: null,
    },
    {
      from: "2026-05-11",
      until: null,
      committee: "総務環境委員会",
      role: "委員長",
    },
  ],
  reviews: [
    {
      session: "reiwa8-12-teireikai",
      committee: "総務環境委員会",
      bills: [
        { id: "b1", number: "議第3号" },
        { id: "b2", number: "議第4号" },
      ],
      questions: 3,
      hearing_questions: 0,
      discussion: true,
    },
    {
      session: "reiwa8-12-teireikai",
      committee: "予算決算特別委員会",
      bills: [{ id: "b3", number: "議第9号" }],
      questions: 2,
      hearing_questions: 0,
      discussion: false,
    },
    {
      // DB にまだ無い会期（コードが先に出たとき）
      session: "reiwa9-03-teireikai",
      committee: "総務環境委員会",
      bills: [{ id: "b9", number: "議第1号" }],
      questions: 5,
      hearing_questions: 0,
      discussion: false,
    },
  ],
};
const data: MembersData = {
  term_label: "令和5年5月〜",
  party_roster: {
    title: "高山市議会議員 会派別名簿",
    as_of: "2026-10-14",
    page_url: "https://www.city.takayama.lg.jp/gikai/1002215/1004700.html",
    pdf_url: "https://www.city.takayama.lg.jp/x.pdf",
  },
  chair_general_questions: 0,
  covered_sessions: ["reiwa9-03-teireikai", "reiwa8-12-teireikai"],
  exchange_total: 10,
  members: [member],
};
const sessions = [
  {
    id: "s1",
    slug: "reiwa8-12-teireikai",
    name: "令和8年第6回定例会（12月定例会）",
    start_date: "2026-11-30",
  },
  {
    id: "s0",
    slug: "reiwa8-09-teireikai",
    name: "令和8年第5回定例会（9月定例会）",
    start_date: "2026-09-07",
  },
];

describe("議員の生成物", () => {
  it("24人が議席番号の順で、問いの合計は会期ごとの質疑の数と同じ", () => {
    expect(membersData.members.map((m) => m.seat)).toEqual(
      Array.from({ length: 24 }, (_, i) => i + 1)
    );
    const total = membersData.members.reduce(
      (n, m) => n + m.reviews.reduce((k, r) => k + r.questions, 0),
      0
    );
    expect(total).toBe(membersData.exchange_total);
    expect(total).toBe(4787);
  });

  it("索引には議案の名前や文を入れていない（id と番号だけ）", () => {
    for (const m of membersData.members) {
      for (const r of m.reviews) {
        for (const b of r.bills)
          expect(Object.keys(b).sort()).toEqual(["id", "number"]);
      }
    }
  });
});

describe("氏名の URL", () => {
  it("字のまま・符号化した形のどちらでも引ける。表に無い氏名は null", () => {
    expect(findMember(data, "倉田博之")?.seat).toBe(19);
    expect(findMember(data, encodeURIComponent("倉田博之"))?.seat).toBe(19);
    expect(findMember(data, "倉田")).toBeNull();
    expect(findMember(data, "%E5%80")).toBeNull();
  });

  it("「千惠子」のような字も、生成物の字で引ける", () => {
    expect(
      findMember(membersData, encodeURIComponent("水野千惠子"))?.seat
    ).toBe(8);
  });
});

describe("頭の字", () => {
  it("会派は通告の会期の範囲つき。1会期だけなら範囲なし", () => {
    expect(member.parties.map(partyLabel)).toEqual([
      "創政・改革クラブ（令和5年6月〜令和7年3月の通告）",
      "創政クラブ（令和8年12月の通告）",
    ]);
  });
  it("期間の字", () => {
    expect(periodLabel("2023-05-11", "2024-05-13", false)).toBe(
      "令和5年5月〜令和6年5月"
    );
    expect(periodLabel("2026-05-11", null, true)).toBe("令和8年5月11日〜");
  });
  it("いまの役は、次の選挙の無いものだけ", () => {
    expect(
      currentRole({
        ...member,
        presiding: [
          { role: "副議長", from: "2023-05-11", until: "2024-05-13" },
        ],
      })
    ).toBeNull();
    expect(
      currentRole({
        ...member,
        presiding: [{ role: "議長", from: "2026-05-11", until: null }],
      })
    ).toBe("議長");
  });
  it("大項目の題は summary の頭（日付・順番）を外して「／」で分ける", () => {
    expect(
      topicTitlesOf("2026年9月16日・6番目。防災について／観光について")
    ).toEqual(["防災について", "観光について"]);
    expect(topicTitlesOf("形の違う要約")).toEqual(["形の違う要約"]);
    expect(topicTitlesOf(null)).toEqual([]);
  });
});

describe("議員のページ", () => {
  const base = {
    sessions,
    questions: [
      {
        id: "q2",
        council_session_id: "s1",
        question_date: "2026-12-09",
        question_order: 2,
        session_day: 1,
        summary: "2026年12月9日・2番目。B",
        questioner_party: "創政クラブ",
      },
      {
        id: "q1",
        council_session_id: "s0",
        question_date: "2026-09-16",
        question_order: 6,
        session_day: 3,
        summary: "2026年9月16日・6番目。A／C",
        questioner_party: "創政クラブ",
      },
    ],
    bills: [
      {
        id: "b1",
        bill_number: "議第3号",
        name: "条例の一部改正について",
        council_session_id: "s1",
      },
      {
        id: "b2",
        bill_number: "議第4号",
        name: "条例の制定について",
        council_session_id: "s1",
      },
      {
        id: "b3",
        bill_number: "議第9号",
        name: "補正予算",
        council_session_id: "s1",
      },
    ],
    reviewSessionIds: ["s1"],
  };

  it("一般質問は会期の新しい順", () => {
    const v = buildMemberPage(data, member, base);
    expect(v.questionCount).toBe(2);
    expect(v.questionSessions.map((s) => s.sessionName)).toEqual([
      "令和8年第6回定例会（12月定例会）",
      "令和8年第5回定例会（9月定例会）",
    ]);
    expect(v.questionSessions[1].items[0]).toEqual({
      id: "q1",
      dateLabel: "令和8年9月16日・6番目",
      titles: ["A", "C"],
    });
  });

  it("DB に無い会期の分は出さない。一括審査はまとまりで1行、議案は1件ずつ数え、問いは1回", () => {
    const v = buildMemberPage(data, member, base);
    expect(v.reviewSessions.map((s) => s.sessionName)).toEqual([
      "令和8年第6回定例会（12月定例会）",
    ]);
    expect(v.reviewSessions[0].committees.map((c) => c.name)).toEqual([
      "総務環境委員会",
      "予算決算特別委員会",
    ]);
    expect(v.reviewSessions[0].committees[0].rows[0]).toMatchObject({
      joint: true,
      questions: 3,
      discussion: true,
    });
    expect(v.reviewBillCount).toBe(3);
    expect(v.reviewQuestionCount).toBe(5);
  });

  it("議案の id が DB に無ければ、その議案を出さない（まとまりの全部が無ければ行ごと）", () => {
    const v = buildMemberPage(data, member, {
      ...base,
      bills: base.bills.filter((b) => b.id !== "b2" && b.id !== "b3"),
    });
    const rows = v.reviewSessions[0].committees.flatMap((c) => c.rows);
    expect(rows).toHaveLength(1);
    expect(rows[0].bills.map((b) => b.number)).toEqual(["議第3号"]);
    expect(v.reviewBillCount).toBe(1);
    expect(v.reviewQuestionCount).toBe(3);
  });

  it("DB に委員会の審査があって索引に無い会期は、断りの1行に名前を出す", () => {
    expect(buildMemberPage(data, member, base).missingReviewSessions).toEqual(
      []
    );
    const v = buildMemberPage(data, member, {
      ...base,
      reviewSessionIds: ["s1", "s0"],
    });
    expect(v.missingReviewSessions).toEqual([
      "令和8年第5回定例会（9月定例会）",
    ]);
    expect(missingReviewNote("令和8年第5回定例会（9月定例会）")).toBe(
      "（令和8年第5回定例会（9月定例会）の委員会の問いは、まだこの一覧に入っていません）"
    );
  });

  it("会派も DB にある会期の通告の分だけ（範囲は DB にある会期で決まる）", () => {
    const v = buildMemberPage(data, member, base);
    expect(v.parties).toEqual([
      { party: "創政クラブ", sessions: ["reiwa8-12-teireikai"] },
    ]);
    // 一覧の会派は名簿の字（DB の会期によらない）。名簿に無い人（辞職）だけ、DB にある会期の最後の通告の会派
    const rows = buildMemberListRows(
      data,
      new Set(["reiwa5-06-teireikai"]),
      new Map()
    );
    expect(rows[0].party).toBe("創政クラブ");
    const resigned = buildMemberListRows(
      { ...data, members: [{ ...member, party: null }] },
      new Set(["reiwa5-06-teireikai"]),
      new Map()
    );
    expect(resigned[0].party).toBe("創政・改革クラブ");
  });

  it("DB で引く議案の id は、索引の議案（重なりなし）", () => {
    expect(reviewBillIds(member)).toEqual(["b1", "b2", "b3", "b9"]);
  });

  it("断り書きは案B：議長の間の一般質問が0なら3つ目に役の1文。1つでもあれば出さない", () => {
    expect(memberNotes({ chair_general_questions: 0 })).toEqual([
      ...MEMBER_NOTES,
      MEMBER_ROLE_NOTE,
    ]);
    expect(memberNotes({ chair_general_questions: 1 })).toEqual([
      ...MEMBER_NOTES,
    ]);
    // いまの記録では0（変換が数え、照合が数え直す）
    expect(membersData.chair_general_questions).toBe(0);
  });

  it("問いが0で委員間討議で発言しただけの議案は、問いをした議案の数に入れず、別に数える", () => {
    const only = {
      session: "reiwa8-12-teireikai",
      committee: "総務環境委員会",
      bills: [{ id: "b5", number: "議第5号" }],
      questions: 0,
      hearing_questions: 0,
      discussion: true,
    };
    const c = reviewCounts([...member.reviews.slice(0, 2), only]);
    expect(c).toEqual({
      billCount: 3,
      questionCount: 5,
      discussionOnlyBillCount: 1,
    });
    // 参考人招致での問いだけの議案は、問いをした議案
    expect(
      reviewCounts([{ ...only, hearing_questions: 2, discussion: false }])
        .billCount
    ).toBe(1);
    expect(discussionOnlyLabel(0)).toBeNull();
    expect(discussionOnlyLabel(3)).toBe(
      "ほかに、問いはなく委員間討議で発言した議案 3件"
    );
    const rows = buildMemberListRows(
      { ...data, members: [{ ...member, reviews: [...member.reviews, only] }] },
      new Set(["reiwa8-12-teireikai"]),
      new Map()
    );
    expect(rows[0].reviewBillCount).toBe(3);
  });

  it("生成物：問いが0の行は委員間討議で発言した議案だけで56組。問いをした議案の数は前と同じ", () => {
    const all = membersData.members.flatMap((m) => m.reviews);
    const zero = all.filter(
      (r) => r.questions === 0 && r.hearing_questions === 0
    );
    expect(zero.length).toBe(56);
    expect(zero.every((r) => r.discussion)).toBe(true);
    expect(all.length - zero.length).toBe(953);
    const billTotal = membersData.members.reduce(
      (n, m) => n + reviewCounts(m.reviews).billCount,
      0
    );
    expect(billTotal).toBe(1427);
  });
});

describe("議員の一覧", () => {
  it("議席番号の順のまま。委員会の議案の数は DB にある会期の分だけ", () => {
    const rows = buildMemberListRows(
      data,
      new Set(["reiwa8-12-teireikai"]),
      new Map([["倉田博之", 14]])
    );
    expect(rows).toEqual([
      {
        seat: 19,
        name: "倉田博之",
        resignedOn: null,
        party: "創政クラブ",
        role: null,
        questionCount: 14,
        reviewBillCount: 3,
      },
    ]);
  });

  it("生成物の24人は、数で並べ替えず議席番号の順", () => {
    const rows = buildMemberListRows(
      membersData,
      new Set(membersData.covered_sessions),
      new Map()
    );
    expect(rows.map((r) => r.seat)).toEqual(
      Array.from({ length: 24 }, (_, i) => i + 1)
    );
  });
});

describe("辞職（議員 第3段階）", () => {
  it("一覧の頭の文は、辞職した議員がいれば「在職した議員」とその数", () => {
    expect(membersIntro(24, "令和5年5月〜")).toBe(
      "いまの任期（令和5年5月〜）の議員24人です。議席番号の順に並べています。"
    );
    expect(membersIntro(24, "令和5年5月〜", 1)).toBe(
      "いまの任期（令和5年5月〜）に在職した議員24人です。うち1人は辞職しています。議席番号の順に並べています。"
    );
  });

  it("印は日付だけ。生成物では益田大輔だけが辞職の日を持ち、数は変わらない", () => {
    expect(resignedLabel("2026-08-17")).toBe("令和8年8月17日 辞職");
    expect(
      membersData.members
        .filter((m) => m.resigned_on)
        .map((m) => [m.seat, m.name, m.resigned_on])
    ).toEqual([[4, "益田大輔", "2026-08-17"]]);
    const rows = buildMemberListRows(
      membersData,
      new Set(membersData.covered_sessions),
      new Map()
    );
    expect(rows.map((r) => r.seat)).toEqual(
      Array.from({ length: 24 }, (_, i) => i + 1)
    );
    expect(rows[3].resignedOn).toBe("2026-08-17");
    expect(rows.filter((r) => r.resignedOn).length).toBe(1);
  });
});

describe("常任委員会の期間（辞職した議員だけ、辞職の日で区切る）", () => {
  it("辞職した議員は、続いている所属の終わりを辞職の日に。前に終わった所属は月まで", () => {
    expect(
      committeePeriodLabel({ from: "2026-05-11", until: null }, "2026-08-17")
    ).toBe("令和8年5月〜令和8年8月17日");
    expect(
      committeePeriodLabel(
        { from: "2025-05-12", until: "2026-05-11" },
        "2026-08-17"
      )
    ).toBe("令和7年5月〜令和8年5月");
  });

  it("ほかの議員は前と同じ", () => {
    expect(
      committeePeriodLabel({ from: "2026-05-11", until: null }, null)
    ).toBe("令和8年5月〜");
    const masuda = membersData.members.find((m) => m.name === "益田大輔");
    expect(
      masuda?.committees.map((c) => committeePeriodLabel(c, masuda.resigned_on))
    ).toEqual([
      "令和5年5月〜令和6年5月",
      "令和6年5月〜令和7年5月",
      "令和7年5月〜令和8年5月",
      "令和8年5月〜令和8年8月17日",
    ]);
  });
});

describe("いまの会派（市の会派別名簿）", () => {
  it("名簿の会派を出す。通告の会派とは別に持つ", () => {
    const m = { ...member, party: "あかつき" };
    expect(currentParty(m, new Set(["reiwa8-12-teireikai"]))).toBe("あかつき");
  });

  it("辞職した議員（名簿に無い）は、最後の通告のときの会派", () => {
    const m = { ...member, party: null, resigned_on: "2026-08-17" };
    expect(currentParty(m, new Set(["reiwa8-12-teireikai"]))).toBe(
      "創政クラブ"
    );
  });

  it("一覧の出典の1行", () => {
    expect(partyRosterNote(data.party_roster, false)).toBe(
      "会派は、市の会派別名簿（令和8年10月14日現在）による。"
    );
    expect(partyRosterNote(data.party_roster, true)).toBe(
      "会派は、市の会派別名簿（令和8年10月14日現在）による。辞職した議員は、最後の通告のときの会派。"
    );
  });

  it("生成物：辞職した議員のほかは名簿の会派を持ち、違っていた3人は名簿の会派", () => {
    const byName = new Map(membersData.members.map((m) => [m.name, m]));
    expect(membersData.members.filter((m) => m.party).length).toBe(23);
    expect(byName.get("益田大輔")?.party).toBeNull();
    expect(byName.get("石原正裕")?.party).toBe("あかつき");
    expect(byName.get("榎隆司")?.party).toBe("無会派");
    expect(byName.get("渡辺甚一")?.party).toBe("市政クラブ");
    const rows = buildMemberListRows(
      membersData,
      new Set(membersData.covered_sessions),
      new Map()
    );
    expect(rows.find((r) => r.name === "石原正裕")?.party).toBe("あかつき");
    expect(rows.find((r) => r.name === "益田大輔")?.party).toBe(
      "みんなで未来をつくる会"
    );
    expect(membersData.party_roster.page_url).toMatch(
      /^https:\/\/www\.city\.takayama\.lg\.jp\//
    );
  });
});

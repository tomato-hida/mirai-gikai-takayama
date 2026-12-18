import { describe, expect, it } from "vitest";
import type { CommitteeReviewListRecord } from "../types";
import {
  aboutBillsSessionCounts,
  afterVoteBillNumbers,
  buildCommitteeReviewList,
  compareBillNumber,
  DISCUSSION_LABEL,
  partsPointLabel,
  proposalSessionCounts,
  totalCommitteeReviewCounts,
} from "./build-committee-review-list";

function rec(
  overrides: Partial<CommitteeReviewListRecord>
): CommitteeReviewListRecord {
  return {
    billId: "id",
    billNumber: "議第1号",
    title: "見出し",
    committeeName: "総務環境委員会",
    committeeOrder: 1,
    rontenDate: "2026-03-03",
    shinsaDates: ["2026-03-11"],
    exchangeCount: 8,
    pointCount: 4,
    noQuestionPointCount: 0,
    untouchedCount: 0,
    jointKey: null,
    discussionStatementCount: 0,
    partCount: 0,
    ...overrides,
  };
}

describe("compareBillNumber", () => {
  it("議案番号を数の順に（議第を先に）", () => {
    const list = ["議第23号", "請願第1号", "議第3号", "議第19号", "議第6号"];
    expect([...list].sort(compareBillNumber)).toEqual([
      "議第3号",
      "議第6号",
      "議第19号",
      "議第23号",
      "請願第1号",
    ]);
  });
});

describe("buildCommitteeReviewList", () => {
  it("3月の総務環境委員会の4件の形", () => {
    const groups = buildCommitteeReviewList([
      rec({
        billId: "a",
        billNumber: "議第23号",
        exchangeCount: 16,
        noQuestionPointCount: 2,
        untouchedCount: 2,
      }),
      rec({ billId: "b", billNumber: "議第3号", noQuestionPointCount: 3 }),
      rec({ billId: "c", billNumber: "議第19号", untouchedCount: 1 }),
      rec({ billId: "d", billNumber: "議第6号", untouchedCount: 1 }),
    ]);
    expect(groups).toHaveLength(1);
    expect(groups[0].committeeName).toBe("総務環境委員会");
    expect(groups[0].summaryLine).toBe(
      "論点整理：令和8年3月3日　審査：令和8年3月11日　4件・40問"
    );
    expect(groups[0].summaryParts).toEqual([
      "論点整理：令和8年3月3日",
      "審査：令和8年3月11日",
      "4件・40問",
    ]);
    expect(groups[0].rows.map((r) => r.bills[0].billNumber)).toEqual([
      "議第3号",
      "議第6号",
      "議第19号",
      "議第23号",
    ]);
    expect(groups[0].rows[0]).toEqual({
      key: "bill:b:議第3号",
      bills: [{ billId: "b", billNumber: "議第3号", title: "見出し" }],
      joint: false,
      discussion: false,
      rengou: false,
      keizokuDates: null,
      exchangeLabel: "8問",
      pointLabel: "4つ（質疑が記録に見当たらないもの 3つ）",
      untouchedLabel: "なし",
    });
    expect(groups[0].rows[3].exchangeLabel).toBe("16問");
    expect(groups[0].rows[3].untouchedLabel).toBe("2問");
    expect(groups[0].rows[1].pointLabel).toBe("4つ");
  });

  it("0問は「0問」、委員会は committee_order の順、日付はまとめる", () => {
    const groups = buildCommitteeReviewList([
      rec({
        committeeName: "予算決算特別委員会",
        committeeOrder: 4,
        rontenDate: null,
        shinsaDates: ["2026-03-16", "2026-03-17"],
      }),
      rec({
        committeeName: "福祉文教委員会",
        committeeOrder: 2,
        exchangeCount: 0,
        shinsaDates: ["2026-03-12"],
      }),
      rec({
        committeeName: "福祉文教委員会",
        committeeOrder: 2,
        billNumber: "議第2号",
        rontenDate: "2026-03-04",
        shinsaDates: ["2026-03-12"],
      }),
    ]);
    expect(groups.map((g) => g.committeeName)).toEqual([
      "福祉文教委員会",
      "予算決算特別委員会",
    ]);
    expect(groups[0].summaryLine).toBe(
      "論点整理：令和8年3月3日、令和8年3月4日　審査：令和8年3月12日　2件・8問"
    );
    expect(groups[0].rows[0].exchangeLabel).toBe("0問");
    expect(groups[1].summaryLine).toBe(
      "審査：令和8年3月16日、令和8年3月17日　1件・8問"
    );
    expect(groups[1].summaryParts).toEqual([
      "審査：令和8年3月16日、令和8年3月17日",
      "1件・8問",
    ]);
  });

  it("一括審査は1行（議案は番号の順、数は1回だけ）、論点が無い議案と委員間討議", () => {
    const j = "議第13号・議第20号・議第21号・議第22号";
    const groups = buildCommitteeReviewList([
      rec({ billId: "e", billNumber: "議第14号", exchangeCount: 4 }),
      rec({ billId: "f", billNumber: "議第21号", jointKey: j }),
      rec({ billId: "g", billNumber: "議第13号", jointKey: j }),
      rec({ billId: "h", billNumber: "議第22号", jointKey: j }),
      rec({ billId: "i", billNumber: "議第20号", jointKey: j }),
      rec({
        billId: "k",
        billNumber: "議第4号",
        exchangeCount: 1,
        pointCount: 0,
      }),
      rec({ billId: "m", billNumber: "議第9号", discussionStatementCount: 15 }),
    ]);
    const g = groups[0];
    expect(g.summaryLine).toBe(
      "論点整理：令和8年3月3日　審査：令和8年3月11日　7件・21問"
    );
    expect(g.rows.map((r) => r.bills.map((b) => b.billNumber))).toEqual([
      ["議第4号"],
      ["議第9号"],
      ["議第13号", "議第20号", "議第21号", "議第22号"],
      ["議第14号"],
    ]);
    expect(g.rows[2].joint).toBe(true);
    expect(g.rows[2].key).toBe(j);
    expect(g.rows[0].pointLabel).toBe("論点の表なし");
    expect(g.rows[1].discussion).toBe(true);
    expect(g.rows[3].discussion).toBe(false);
  });

  it("質疑が0問の議案（6月の議第45号の形）：0問、論点の表なし、はい・いいえは「なし」", () => {
    const groups = buildCommitteeReviewList([
      rec({
        billNumber: "議第45号",
        committeeName: "産業建設委員会",
        committeeOrder: 3,
        rontenDate: "2026-06-04",
        shinsaDates: ["2026-06-18"],
        exchangeCount: 0,
        pointCount: 0,
        noQuestionPointCount: 0,
        untouchedCount: 0,
      }),
    ]);
    expect(groups[0].summaryLine).toBe(
      "論点整理：令和8年6月4日　審査：令和8年6月18日　1件・0問"
    );
    expect(groups[0].rows[0].exchangeLabel).toBe("0問");
    expect(groups[0].rows[0].pointLabel).toBe("論点の表なし");
    expect(groups[0].rows[0].untouchedLabel).toBe("なし");
  });

  it("論点の数が10以上なら「○個」、9以下は「○つ」（6月の議第43号・議第41号の形）", () => {
    const groups = buildCommitteeReviewList([
      rec({ billNumber: "議第41号", pointCount: 7, noQuestionPointCount: 2 }),
      rec({ billNumber: "議第43号", pointCount: 11, noQuestionPointCount: 1 }),
      rec({ billNumber: "議第44号", pointCount: 9 }),
      rec({ billNumber: "議第46号", pointCount: 10 }),
    ]);
    expect(groups[0].rows.map((r) => r.pointLabel)).toEqual([
      "7つ（質疑が記録に見当たらないもの 2つ）",
      "11個（質疑が記録に見当たらないもの 1つ）",
      "9つ",
      "10個",
    ]);
  });

  it("論点整理の回が無い委員会（予算決算特別委員会、6月の議第49号の形）：論点整理の日を書かず、論点は「論点整理の記録なし」", () => {
    const groups = buildCommitteeReviewList([
      rec({
        billNumber: "議第45号",
        committeeName: "産業建設委員会",
        committeeOrder: 3,
        rontenDate: "2026-06-04",
        shinsaDates: ["2026-06-18"],
        exchangeCount: 0,
        pointCount: 0,
      }),
      rec({
        billNumber: "議第49号",
        committeeName: "予算決算特別委員会",
        committeeOrder: 4,
        rontenDate: null,
        shinsaDates: ["2026-06-19"],
        exchangeCount: 9,
        pointCount: 0,
      }),
    ]);
    expect(groups.map((g) => g.committeeName)).toEqual([
      "産業建設委員会",
      "予算決算特別委員会",
    ]);
    expect(groups[0].rows[0].pointLabel).toBe("論点の表なし");
    expect(groups[1].summaryLine).toBe("審査：令和8年6月19日　1件・9問");
    expect(groups[1].rows[0].pointLabel).toBe("論点整理の記録なし");
    expect(groups[1].rows[0].untouchedLabel).toBe("なし");
  });

  it("審査の区切りを持つ議案（3月の議第28号の形）：論点は「論点整理の記録なし（審査の区切り 9つ）」、審査の日は3つ", () => {
    const groups = buildCommitteeReviewList([
      rec({
        billNumber: "議第24号",
        committeeName: "予算決算特別委員会",
        committeeOrder: 4,
        rontenDate: null,
        shinsaDates: ["2026-03-16"],
        exchangeCount: 6,
        pointCount: 0,
      }),
      rec({
        billNumber: "議第28号",
        committeeName: "予算決算特別委員会",
        committeeOrder: 4,
        rontenDate: null,
        shinsaDates: ["2026-03-16", "2026-03-17"],
        exchangeCount: 432,
        pointCount: 0,
        untouchedCount: 9,
        discussionStatementCount: 5,
        partCount: 9,
      }),
      rec({
        billNumber: "議第29号",
        committeeName: "予算決算特別委員会",
        committeeOrder: 4,
        rontenDate: null,
        shinsaDates: ["2026-03-18"],
        exchangeCount: 31,
        pointCount: 0,
      }),
    ]);
    expect(groups[0].summaryParts).toEqual([
      "審査：令和8年3月16日、令和8年3月17日、令和8年3月18日",
      "3件・469問",
    ]);
    expect(groups[0].rows.map((r) => r.pointLabel)).toEqual([
      "論点整理の記録なし",
      "論点整理の記録なし（審査の区切り 9つ）",
      "論点整理の記録なし",
    ]);
    expect(groups[0].rows[1].exchangeLabel).toBe("432問");
    expect(groups[0].rows[1].untouchedLabel).toBe("9問");
    expect(groups[0].rows[1].discussion).toBe(true);
  });
});

describe("partsPointLabel（審査の区切りの数）", () => {
  it("9以下は「○つ」、10以上は論点の数と同じく「○個」", () => {
    expect(partsPointLabel(9)).toBe("論点整理の記録なし（審査の区切り 9つ）");
    expect(partsPointLabel(13)).toBe("論点整理の記録なし（審査の区切り 13個）");
  });
});

describe("totalCommitteeReviewCounts", () => {
  it("委員会ごとの「○件・○問」を足す（一括審査の問いは、まとまりで1回だけ）", () => {
    const records = [
      rec({ billId: "a", billNumber: "議第1号", exchangeCount: 5 }),
      rec({
        billId: "b",
        billNumber: "議第2号",
        exchangeCount: 7,
        jointKey: "j",
      }),
      rec({
        billId: "c",
        billNumber: "議第3号",
        exchangeCount: 7,
        jointKey: "j",
      }),
      rec({
        billId: "d",
        billNumber: "議第4号",
        committeeName: "産業建設委員会",
        committeeOrder: 3,
        exchangeCount: 4,
      }),
    ];
    const groups = buildCommitteeReviewList(records);
    expect(groups.map((g) => g.summaryParts.at(-1))).toEqual([
      "3件・12問",
      "1件・4問",
    ]);
    expect(totalCommitteeReviewCounts(records)).toMatchObject({
      billCount: 4,
      exchangeTotal: 16,
    });
    expect(totalCommitteeReviewCounts([])).toEqual({
      billCount: 0,
      exchangeTotal: 0,
      zeroQuestionBillCount: 0,
      pointTotal: 0,
      missingPointTotal: 0,
      noRontenBillCount: 0,
    });
  });

  it("会期ごとの集計：0問の議案は1件ずつ、論点は一括審査のまとまりで1回だけ、論点整理の記録が無い委員会の議案は論点に入れない", () => {
    const records = [
      // 1件だけの議案（論点4つ・見当たらない1つ）
      rec({
        billId: "a",
        billNumber: "議第1号",
        pointCount: 4,
        noQuestionPointCount: 1,
      }),
      // 一括審査（3件・0問・論点2つ・見当たらない2つ）：論点は1回だけ、0問の議案は3件
      ...["議第2号", "議第3号", "議第4号"].map((n) =>
        rec({
          billId: n,
          billNumber: n,
          exchangeCount: 0,
          pointCount: 2,
          noQuestionPointCount: 2,
          jointKey: "議第2号・議第3号・議第4号",
        })
      ),
      // 2つの委員会の論点整理の回がある議案（議第100号）：両方の論点を合わせた数（17）
      rec({
        billId: "e",
        billNumber: "議第100号",
        committeeName: "産業建設委員会",
        committeeOrder: 3,
        exchangeCount: 80,
        pointCount: 17,
        noQuestionPointCount: 2,
        rengouName: "産業建設委員会総務環境委員会連合審査会",
      }),
      // 論点整理の記録が無い委員会（0問の議案も1件）
      rec({
        billId: "f",
        billNumber: "議第121号",
        committeeName: "予算決算特別委員会",
        committeeOrder: 4,
        rontenDate: null,
        exchangeCount: 0,
        pointCount: 0,
      }),
    ];
    expect(totalCommitteeReviewCounts(records)).toEqual({
      billCount: 6,
      exchangeTotal: 8 + 0 + 80 + 0,
      zeroQuestionBillCount: 4,
      pointTotal: 4 + 2 + 17,
      missingPointTotal: 1 + 2 + 2,
      noRontenBillCount: 1,
    });
  });
});

describe("連合審査会の札", () => {
  it("連合審査会の議案の行だけ rengou が true。数は1件・やり取りの数", () => {
    const groups = buildCommitteeReviewList([
      rec({
        billId: "e",
        billNumber: "議第100号",
        committeeName: "産業建設委員会",
        committeeOrder: 3,
        exchangeCount: 80,
        pointCount: 17,
        noQuestionPointCount: 2,
        discussionStatementCount: 22,
        rengouName: "産業建設委員会総務環境委員会連合審査会",
      }),
      rec({
        billId: "g",
        billNumber: "議第102号",
        committeeName: "産業建設委員会",
        committeeOrder: 3,
        exchangeCount: 5,
        rengouName: null,
      }),
    ]);
    expect(
      groups[0].rows.map((r) => [r.bills[0].billNumber, r.rengou])
    ).toEqual([
      ["議第100号", true],
      ["議第102号", false],
    ]);
    expect(groups[0].rows[0].pointLabel).toBe(
      "17個（質疑が記録に見当たらないもの 2つ）"
    );
    expect(groups[0].summaryParts.at(-1)).toBe("2件・85問");
  });
});

describe("閉会中の継続審査の札", () => {
  it("継続審査の議案（令和6年9月の議第97・98号）の日は見出しに入れず、行に札と日を出す。件と問いは会期に数える", () => {
    const groups = buildCommitteeReviewList([
      rec({
        billId: "a",
        billNumber: "議第81号",
        committeeName: "福祉文教委員会",
        rontenDate: "2024-09-05",
        shinsaDates: ["2024-09-17"],
        exchangeCount: 5,
      }),
      rec({
        billId: "b",
        billNumber: "議第97号",
        committeeName: "福祉文教委員会",
        rontenDate: "2024-10-11",
        shinsaDates: ["2024-10-18"],
        exchangeCount: 20,
        jointKey: "議第97号・議第98号",
        keizoku: true,
      }),
      rec({
        billId: "c",
        billNumber: "議第98号",
        committeeName: "福祉文教委員会",
        rontenDate: "2024-10-11",
        shinsaDates: ["2024-10-18"],
        exchangeCount: 20,
        jointKey: "議第97号・議第98号",
        keizoku: true,
      }),
    ]);
    expect(groups[0].summaryParts).toEqual([
      "論点整理：令和6年9月5日",
      "審査：令和6年9月17日",
      "3件・25問",
    ]);
    expect(groups[0].rows.map((r) => r.keizokuDates)).toEqual([
      null,
      "論点整理：令和6年10月11日　審査：令和6年10月18日",
    ]);
  });
});

describe("aboutBillsSessionCounts（どの議案についての問いかの札。2026-12-18）", () => {
  it("札がある一括審査が無い会期は null（0とは数えない）", () => {
    expect(
      aboutBillsSessionCounts([rec({}), rec({ jointKey: "議第1号・議第2号" })])
    ).toBeNull();
    expect(aboutBillsSessionCounts([])).toBeNull();
  });

  it("まとまりの数・議案の数・名指しの問いが無い議案の数（2つにまたがる札はどちらにも数える）", () => {
    const tagged = [["議第2号"], ["議第2号", "議第3号"]];
    const jk = "議第1号・議第2号・議第3号";
    const rows = ["議第1号", "議第2号", "議第3号"].map((n) =>
      rec({ billNumber: n, jointKey: jk, aboutBillsTagged: tagged })
    );
    const other = rec({
      billNumber: "議第9号",
      committeeName: "福祉文教委員会",
      jointKey: "議第9号・議第10号",
      aboutBillsTagged: [["議第9号"]],
    });
    const other2 = rec({
      billNumber: "議第10号",
      committeeName: "福祉文教委員会",
      jointKey: "議第9号・議第10号",
      aboutBillsTagged: [["議第9号"]],
    });
    expect(
      aboutBillsSessionCounts([
        ...rows,
        other,
        other2,
        rec({ billNumber: "議第20号" }),
      ])
    ).toEqual({
      groupCount: 2,
      billCount: 5,
      unnamedBillCount: 2,
    });
  });
});

describe("討議をするかを起立で決めた議案と、採決のあとの協議（2026-12-18、令和5年 第7段階）", () => {
  // 令和5年9月：議第83号（討議をした。委員間討議の発言13）、認第1号・認第5号（しなかった。討議の発言0）
  const r509 = [
    rec({
      billId: "83",
      billNumber: "議第83号",
      committeeName: "福祉文教委員会",
      committeeOrder: 2,
      discussionStatementCount: 13,
      proposalResult: "held",
    }),
    rec({
      billId: "n1",
      billNumber: "認第1号",
      committeeName: "予算決算特別委員会",
      committeeOrder: 4,
      rontenDate: null,
      pointCount: 0,
      partCount: 12,
      proposalResult: "not_held",
    }),
    rec({
      billId: "n5",
      billNumber: "認第5号",
      committeeName: "予算決算特別委員会",
      committeeOrder: 4,
      rontenDate: null,
      pointCount: 0,
      proposalResult: "not_held",
    }),
    rec({
      billId: "103",
      billNumber: "議第103号",
      committeeName: "産業建設委員会",
      committeeOrder: 3,
      discussionStatementCount: 11,
      afterVote: true,
    }),
    rec({ billId: "95", billNumber: "議第95号" }),
  ];

  it("数は一覧の行から：3（討議をした1、しなかった2）。持たない会期は null", () => {
    expect(proposalSessionCounts(r509)).toEqual({
      billCount: 3,
      heldCount: 1,
      notHeldCount: 2,
    });
    expect(
      proposalSessionCounts([rec({}), rec({ proposalResult: null })])
    ).toBeNull();
    expect(proposalSessionCounts([])).toBeNull();
  });

  it("一覧の「委員間討議あり」は、討議をした議第83号だけ（認第1・5号は何も出ない。討議の発言の数で決めたまま）", () => {
    const rows = buildCommitteeReviewList(r509).flatMap((g) => g.rows);
    const mark = (n: string) =>
      rows.find((r) => r.bills.some((b) => b.billNumber === n))?.discussion;
    expect(mark("議第83号")).toBe(true);
    expect(mark("認第1号")).toBe(false);
    expect(mark("認第5号")).toBe(false);
    expect(DISCUSSION_LABEL).toBe("委員間討議あり");
  });

  it("採決のあとの協議がある議案の番号（議案番号の順。重ねない）", () => {
    expect(afterVoteBillNumbers(r509)).toEqual(["議第103号"]);
    expect(
      afterVoteBillNumbers([
        rec({ billNumber: "議第40号", afterVote: true }),
        rec({ billNumber: "議第39号", afterVote: true }),
        rec({ billNumber: "議第39号", afterVote: true, committeeName: "別" }),
        rec({ billNumber: "議第41号" }),
      ])
    ).toEqual(["議第39号", "議第40号"]);
    expect(afterVoteBillNumbers([rec({})])).toEqual([]);
  });
});

describe("請願の審査の行（2026-12-18、令和5年 第11段階）", () => {
  it("請願の審査の行だけ、種類の札と結果を持つ。会期の数は請願の審査がある会期だけ", async () => {
    const m = await import("./build-committee-review-list");
    const counts = m.petitionListCounts("不採択", [
      { answers: [{ role: "請願者（参考人）" }] },
      { answers: [{ role: "紹介議員" }] },
      { answers: [{ role: "請願者（参考人）" }] },
    ]);
    expect(counts).toEqual({
      result: "不採択",
      hearingPetitionerCount: 2,
      hearingIntroducerCount: 1,
    });
    const rec = {
      billId: "p",
      billNumber: "請願第1号",
      title: "請願",
      committeeName: "福祉文教委員会",
      committeeOrder: 2,
      rontenDate: "2023-06-06",
      shinsaDates: ["2023-06-16"],
      exchangeCount: 12,
      pointCount: 0,
      noQuestionPointCount: 0,
      untouchedCount: 0,
      jointKey: null,
      discussionStatementCount: 8,
      partCount: 0,
      rengouName: null,
      keizoku: false,
    };
    const groups = m.buildCommitteeReviewList([{ ...rec, petition: counts }]);
    expect(groups[0].rows[0].petition).toEqual({
      label: "請願の審査",
      result: "結果：不採択",
    });
    expect(groups[0].rows[0].exchangeLabel).toBe("12問");
    const plain = m.buildCommitteeReviewList([rec]);
    expect("petition" in plain[0].rows[0]).toBe(false);
    expect(m.petitionSessionCounts([{ ...rec, petition: counts }])).toEqual({
      reviewCount: 1,
      hearingExchangeCount: 3,
      questionCount: 12,
    });
    expect(m.petitionSessionCounts([rec])).toBeNull();
  });
});

import { describe, expect, it } from "vitest";
import type { CommitteeExchange, CommitteeReviewRecord } from "../types";
import {
  AFTER_VOTE_BADGE,
  AFTER_VOTE_CONVEYED_HEADING,
  AFTER_VOTE_DECIDED_HEADING,
  buildCommitteeReviewView,
  CHAIR_AFTER_HEADING,
  COMMITTEE_REVIEW_NOTES,
  circledNumber,
  formatReiwaDate,
  keizokuNote,
  NO_QUESTION_NOTE,
  NO_HONKAIGI_SHITSUGI_LINE,
  NO_QUESTIONER,
  NO_RONTEN_NOTE,
  PARTS_NOTE,
  PROPOSAL_HEADING,
  PROPOSAL_NOTE,
  RONTEN_SOURCES_HEADING,
  rontenRoundLabel,
} from "./build-committee-review-view";

function record(
  overrides: Partial<CommitteeReviewRecord> = {},
  review: Partial<CommitteeReviewRecord["review"]> = {}
): CommitteeReviewRecord {
  return {
    committee_name: "総務環境委員会",
    ronten_date: "2026-03-03",
    shinsa_dates: ["2026-03-11"],
    review: {
      joint_bills: ["議第19号"],
      honkaigi_shitsugi: "本会議における質疑はありませんでした。",
      ronten_sources: ["まとめの全文A", "まとめの全文B"],
      discussion: {
        held: false,
        quotes: ["申出がないようですので、委員間討議を省略します。"],
        statements: [],
        closing: null,
      },
      results: ["御異議なしと認めます。"],
      points: [
        {
          no: 1,
          text: "取得時期変更の経緯",
          missing: null,
          count: 0,
          questioners: [],
          related: [
            { speaker: "消防長", speaker_is_member: false, quote: "言葉A" },
            { speaker: "水野千惠子", speaker_is_member: true, quote: "言葉B" },
          ],
        },
        {
          no: 3,
          text: "請負金額の増額の妥当性",
          missing: "金額の妥当性を尋ねた問いは見当たらない",
          count: 2,
          questioners: ["水野千惠子", "車戸明良"],
          related: [],
        },
      ],
      other: { count: 0, questioners: [] },
      exchanges: [
        {
          no: 1,
          questioner: "水野千惠子",
          questioner_title: "委員",
          points: [3],
          question: "どう算出したか。",
          question_is_quote: false,
          answers: [{ role: "指令課長", summary: "答えた。" }],
          untouched: null,
        },
        {
          no: 2,
          questioner: "車戸明良",
          questioner_title: "委員",
          points: [],
          question: "そういうことを聞いていないです。",
          question_is_quote: true,
          answers: [{ role: "市長", summary: "答えた。" }],
          untouched: { asked: ["問いの言葉"], answered: ["答弁1", "答弁2"] },
        },
      ],
      ...review,
    },
    ...overrides,
  };
}

describe("formatReiwaDate・circledNumber", () => {
  it("令和の日付と丸数字にする", () => {
    expect(formatReiwaDate("2026-03-11")).toBe("令和8年3月11日");
    expect(formatReiwaDate("2019-05-01")).toBe("令和1年5月1日");
    expect(circledNumber(1)).toBe("①");
    expect(circledNumber(20)).toBe("⑳");
    expect(circledNumber(21)).toBe("21");
  });
});

describe("buildCommitteeReviewView", () => {
  it("1行のまとめ（論点整理の日・審査の日・3つの言葉）", () => {
    const v = buildCommitteeReviewView(record());
    expect(v.summaryLines).toEqual([
      "総務環境委員会",
      "論点整理：令和8年3月3日",
      "審査：令和8年3月11日",
      "本会議の質疑：「本会議における質疑はありませんでした。」",
      "委員間討議：「申出がないようですので、委員間討議を省略します。」",
      "結果：「御異議なしと認めます。」",
    ]);
  });

  it("審査が2日なら「、」でつなぎ、論点整理の日が空なら出さない", () => {
    const v = buildCommitteeReviewView(
      record({
        ronten_date: null,
        shinsa_dates: ["2026-03-16", "2026-03-17"],
      })
    );
    expect(v.summaryLines.slice(0, 2)).toEqual([
      "総務環境委員会",
      "審査：令和8年3月16日、令和8年3月17日",
    ]);
    expect(v.sourceText).toBe(
      "出典：高山市議会 総務環境委員会記録（令和8年3月16日、令和8年3月17日）。高山市議会の会議録検索システムで読めます。"
    );
  });

  it("出典は論点整理の日、審査の日の順", () => {
    expect(buildCommitteeReviewView(record()).sourceText).toBe(
      "出典：高山市議会 総務環境委員会記録（令和8年3月3日、令和8年3月11日）。高山市議会の会議録検索システムで読めます。"
    );
  });

  it("数が0の論点と related（委員には「委員」を付ける）", () => {
    const p = buildCommitteeReviewView(record()).points[0];
    expect(p.label).toBe("① 取得時期変更の経緯");
    expect(p.count).toBe(0);
    expect(p.countLabel).toBe("質疑は記録に見当たらない");
    expect(p.questioners).toBe("");
    expect(p.related).toEqual([
      { speaker: "消防長", quote: "言葉A" },
      { speaker: "水野千惠子委員", quote: "言葉B" },
    ]);
  });

  it("missing と、尋ねた委員を「、」でつなぐ", () => {
    const p = buildCommitteeReviewView(record()).points[1];
    expect(p.label).toBe("③ 請負金額の増額の妥当性");
    expect(p.count).toBe(2);
    expect(p.countLabel).toBe("2問");
    expect(p.questioners).toBe("水野千惠子、車戸明良");
    expect(p.missing).toBe("金額の妥当性を尋ねた問いは見当たらない");
  });

  it("論点のほかが0なら行を出さない、1以上なら数と委員", () => {
    expect(buildCommitteeReviewView(record()).other).toBeNull();
    const v = buildCommitteeReviewView(
      record(
        {},
        { other: { count: 13, questioners: ["水野千惠子", "榎隆司"] } }
      )
    );
    expect(v.other).toEqual({
      countLabel: "13問",
      questioners: "水野千惠子、榎隆司",
    });
  });

  it("やり取り：委員・論点の札・question_is_quote・untouched", () => {
    const v = buildCommitteeReviewView(record());
    expect(v.exchangesLabel).toBe("質疑と答弁の要約（記録の順）　2問");
    expect(v.exchanges[0]).toEqual({
      key: 1,
      no: 1,
      questioner: "水野千惠子委員",
      questionerCommittee: null,
      aboutBills: null,
      pointLabels: ["論点③"],
      question: "どう算出したか。",
      answers: [{ role: "指令課長", summary: "答えた。", dateNote: null }],
      untouched: null,
      chairBefore: [],
      chairDuring: [],
      chairBeforeAnswer: [],
      chairBetween: [],
      chairAfter: [],
    });
    expect(v.exchanges[1].pointLabels).toEqual(["論点のほか"]);
    expect(v.exchanges[1].question).toBe(
      "「そういうことを聞いていないです。」"
    );
    expect(v.exchanges[1].untouched).toEqual({
      asked: "問い：「問いの言葉」",
      answered: "答弁：「答弁1」、「答弁2」",
    });
  });

  it("別の日の委員会での答弁（date）：dateNote に「令和…の委員会での答弁」。date の無い答弁は null", () => {
    const base = record();
    const v = buildCommitteeReviewView(
      record(
        {},
        {
          exchanges: [
            {
              ...base.review.exchanges[0],
              answers: [
                { role: "森林・環境政策部長", summary: "答えた。" },
                {
                  role: "森林・環境政策部長",
                  summary: "訂正した。",
                  date: "2025-12-17",
                },
              ],
            },
          ],
        }
      )
    );
    expect(v.exchanges[0].answers).toEqual([
      { role: "森林・環境政策部長", summary: "答えた。", dateNote: null },
      {
        role: "森林・環境政策部長",
        summary: "訂正した。",
        dateNote: "令和7年12月17日の委員会での答弁",
      },
    ]);
  });

  it("質疑の途中の委員長の言葉（chair）：前は chairBefore、途中は chairDuring に、記録の文字のまま「」で", () => {
    const base = record();
    const v = buildCommitteeReviewView(
      record(
        {},
        {
          exchanges: [
            {
              ...base.review.exchanges[0],
              chair: [
                {
                  position: "before",
                  text: "条ずれの部分からの質疑でお願いいたします。",
                },
              ],
            },
            {
              ...base.review.exchanges[1],
              chair: [
                {
                  position: "during",
                  text: "条文整理に関する質疑でお願いいたします。",
                },
                { position: "before", text: "前の言葉。" },
              ],
            },
          ],
        }
      )
    );
    expect(v.exchanges[0].chairBefore).toEqual([
      "委員長（問いの前に）：「条ずれの部分からの質疑でお願いいたします。」",
    ]);
    expect(v.exchanges[0].chairDuring).toEqual([]);
    expect(v.exchanges[1].chairBefore).toEqual([
      "委員長（問いの前に）：「前の言葉。」",
    ]);
    expect(v.exchanges[1].chairDuring).toEqual([
      "委員長（問いの途中で）：「条文整理に関する質疑でお願いいたします。」",
    ]);
    // chair が無いやり取り（3月・6月）は、どちらも空
    const plain = buildCommitteeReviewView(record());
    expect(plain.exchanges.map((e) => [e.chairBefore, e.chairDuring])).toEqual([
      [[], []],
      [[], []],
    ]);
  });

  it("答弁の前（before_answer）は chairBeforeAnswer に、答弁の途中（between）は chairBetween に、記録の文字のまま「」で", () => {
    const base = record();
    const v = buildCommitteeReviewView(
      record(
        {},
        {
          exchanges: [
            {
              ...base.review.exchanges[0],
              answers: [
                { role: "指令課長", summary: "答えた。" },
                { role: "指令課長", summary: "続けて答えた。" },
              ],
              chair: [
                {
                  position: "between",
                  after_answer: 1,
                  text: "移住先地域については分からない。",
                },
              ],
            },
            {
              ...base.review.exchanges[1],
              chair: [
                {
                  position: "before_answer",
                  text: "事業全般の執行率ということだと思いますが。",
                },
              ],
            },
          ],
        }
      )
    );
    expect(v.exchanges[0].chairBetween).toEqual([
      {
        afterAnswer: 1,
        line: "委員長（答弁の途中で）：「移住先地域については分からない。」",
      },
    ]);
    expect(v.exchanges[0].chairBeforeAnswer).toEqual([]);
    expect(v.exchanges[0].chairDuring).toEqual([]);
    expect(v.exchanges[1].chairBeforeAnswer).toEqual([
      "委員長（答弁の前に）：「事業全般の執行率ということだと思いますが。」",
    ]);
    expect(v.exchanges[1].chairBetween).toEqual([]);
    expect(v.exchanges[1].chairDuring).toEqual([]);
  });

  it("委員長のまとめを「」に入れ、注記は4文", () => {
    const v = buildCommitteeReviewView(record());
    expect(v.rontenSources).toEqual(["「まとめの全文A」", "「まとめの全文B」"]);
    expect(COMMITTEE_REVIEW_NOTES).toEqual([
      "問いと答弁は、委員会記録をもとにした要約です。",
      "論点は、論点整理での委員長のまとめから、このサイトが切り出したものです。",
      "どの問いをどの論点に当てたかは、このサイトの読み方です。",
      "「質疑は記録に見当たらない」は、その論点を直接尋ねた問いが記録に無いということで、審査をしていないという意味ではありません。",
    ]);
    expect(RONTEN_SOURCES_HEADING).toBe("論点整理での委員長のまとめ");
  });

  it("一括審査の行（件数は joint_bills から）と、結果が2つ", () => {
    const v = buildCommitteeReviewView(
      record(
        {},
        {
          joint_bills: ["議第13号", "議第20号", "議第21号", "議第22号"],
          results: [
            "御異議がありますので、起立により採決します。",
            "起立多数です。",
          ],
        }
      )
    );
    expect(v.summaryLines).toEqual([
      "総務環境委員会",
      "論点整理：令和8年3月3日",
      "審査：令和8年3月11日",
      "一括審査：議第13号、議第20号、議第21号、議第22号（この4件は一括して審査されました。論点と質疑は4件に共通です）",
      "本会議の質疑：「本会議における質疑はありませんでした。」",
      "委員間討議：「申出がないようですので、委員間討議を省略します。」",
      "結果：「御異議がありますので、起立により採決します。」「起立多数です。」",
    ]);
  });

  it("委員間討議（討議があった議案だけ）", () => {
    expect(buildCommitteeReviewView(record()).discussion).toBeNull();
    const v = buildCommitteeReviewView(
      record(
        {},
        {
          discussion: {
            held: true,
            quotes: ["申出がありましたので、これより委員間討議を行います。"],
            statements: [
              { no: 1, speaker: "坂下美千代", summary: "要約1。" },
              { no: 2, speaker: "伊東寿充", summary: "要約2。" },
            ],
            closing: "以上で、委員間討議を終結します。",
          },
        }
      )
    );
    expect(v.summaryLines[4]).toBe(
      "委員間討議：「申出がありましたので、これより委員間討議を行います。」"
    );
    expect(v.discussion).toEqual({
      label: "委員間討議の発言の要約（記録の順）　2",
      statements: [
        { no: 1, speaker: "坂下美千代委員", summary: "要約1。" },
        { no: 2, speaker: "伊東寿充委員", summary: "要約2。" },
      ],
      closing: "「以上で、委員間討議を終結します。」",
    });
  });

  it("副委員長の札と、論点が無い議案（札も other も無い）", () => {
    const v = buildCommitteeReviewView(
      record(
        {},
        {
          points: [],
          other: undefined,
          exchanges: [
            {
              no: 1,
              questioner: "益田大輔",
              questioner_title: "副委員長",
              points: [],
              question: "問い。",
              question_is_quote: false,
              answers: [{ role: "農務課長", summary: "答えた。" }],
              untouched: null,
            },
          ],
        }
      )
    );
    expect(v.hasPoints).toBe(false);
    expect(v.other).toBeNull();
    expect(v.exchanges[0].questioner).toBe("益田大輔副委員長");
    expect(v.exchanges[0].pointLabels).toEqual([]);
  });

  it("質疑が0問の議案（6月の議第45号の形）：見出しは0問、委員長の言葉を2行目に", () => {
    const v = buildCommitteeReviewView(
      record(
        {},
        {
          points: [],
          other: undefined,
          exchanges: [],
          no_question:
            "それでは、御質疑はないようですので、以上で質疑を終わります。",
        }
      )
    );
    expect(v.exchangesLabel).toBe("質疑と答弁の要約（記録の順）　0問");
    expect(v.exchanges).toEqual([]);
    expect(v.noQuestionLines).toEqual([
      NO_QUESTION_NOTE,
      "委員長：「それでは、御質疑はないようですので、以上で質疑を終わります。」",
    ]);
    expect(NO_QUESTION_NOTE).toBe("委員の質疑は、記録にありません。");
    expect(v.hasPoints).toBe(false);
    expect(v.rontenSources).toEqual(["「まとめの全文A」", "「まとめの全文B」"]);
  });

  it("質疑がある議案（no_question を持たない3月の形）は、0問の2行を出さない", () => {
    expect(buildCommitteeReviewView(record()).noQuestionLines).toBeNull();
  });

  it("論点整理の回が無い委員会（予算決算特別委員会）：注記は2文、論点整理と本会議の質疑の行・論点の札は出さない", () => {
    const v = buildCommitteeReviewView(
      record(
        {
          committee_name: "予算決算特別委員会",
          ronten_date: null,
          shinsa_dates: ["2026-06-19"],
        },
        {
          honkaigi_shitsugi: null,
          ronten_sources: [],
          points: [],
          other: undefined,
          has_ronten: false,
        }
      )
    );
    expect(v.summaryLines).toEqual([
      "予算決算特別委員会",
      "審査：令和8年6月19日",
      "委員間討議：「申出がないようですので、委員間討議を省略します。」",
      "結果：「御異議なしと認めます。」",
    ]);
    expect(v.notes).toEqual([
      "問いと答弁は、委員会記録をもとにした要約です。",
      NO_RONTEN_NOTE,
    ]);
    expect(v.rontenSources).toEqual([]);
    expect(v.hasPoints).toBe(false);
    expect(v.exchanges.every((e) => e.pointLabels.length === 0)).toBe(true);
    expect(v.sourceText).toBe(
      "出典：高山市議会 予算決算特別委員会記録（令和8年6月19日）。高山市議会の会議録検索システムで読めます。"
    );
  });

  it("委員間討議の中の委員長の言葉（3月の議第29・33号の形）：記録の順に「委員長：「…」」で、番号も数も付けない", () => {
    const v = buildCommitteeReviewView(
      record(
        {},
        {
          discussion: {
            held: true,
            quotes: ["申出がありましたので、これより委員間討議を行います。"],
            statements: [
              { no: 1, speaker: "坂下美千代", summary: "要約1。" },
              { chair: true, text: "論点にはならないと思いますので。" },
              { no: 2, speaker: "伊東寿充", summary: "要約2。" },
              { chair: true, text: "ほかにありませんか。" },
            ],
            closing: "以上で、委員間討議を終結します。",
          },
        }
      )
    );
    expect(v.discussion).toEqual({
      label: "委員間討議の発言の要約（記録の順）　2",
      statements: [
        { no: 1, speaker: "坂下美千代委員", summary: "要約1。" },
        { chair: true, text: "委員長：「論点にはならないと思いますので。」" },
        { no: 2, speaker: "伊東寿充委員", summary: "要約2。" },
        { chair: true, text: "委員長：「ほかにありませんか。」" },
      ],
      closing: "「以上で、委員間討議を終結します。」",
    });
  });

  it("委員間討議についての委員長の言葉が無い議案（3月の議第30号の形）：まとめの行に委員間討議を出さず、質疑は0問の形", () => {
    const v = buildCommitteeReviewView(
      record(
        {
          committee_name: "予算決算特別委員会",
          ronten_date: null,
          shinsa_dates: ["2026-03-18"],
        },
        {
          honkaigi_shitsugi: null,
          ronten_sources: [],
          points: [],
          other: undefined,
          has_ronten: false,
          discussion: {
            held: false,
            quotes: [],
            statements: [],
            closing: null,
          },
          exchanges: [],
          no_question:
            "御質疑はないようでありますので、以上で質疑を終わります。",
        }
      )
    );
    expect(v.summaryLines).toEqual([
      "予算決算特別委員会",
      "審査：令和8年3月18日",
      "結果：「御異議なしと認めます。」",
    ]);
    expect(v.discussion).toBeNull();
    expect(v.noQuestionLines).toEqual([
      NO_QUESTION_NOTE,
      "委員長：「御質疑はないようでありますので、以上で質疑を終わります。」",
    ]);
  });

  it("常任委員会（has_ronten を持たない）の注記は4文のまま", () => {
    expect(buildCommitteeReviewView(record()).notes).toEqual(
      COMMITTEE_REVIEW_NOTES
    );
  });

  it("常任委員会と、論点整理の回が無い委員会（区切りを持たない）は、審査の方法・区切りの表・区切りごとの質疑を持たない", () => {
    for (const v of [
      buildCommitteeReviewView(record()),
      buildCommitteeReviewView(
        record({ ronten_date: null }, { has_ronten: false, points: [] })
      ),
    ]) {
      expect(v.methodLine).toBeNull();
      expect(v.partRows).toBeNull();
      expect(v.exchangeGroups).toBeNull();
      expect(v.exchanges.map((e) => [e.key, e.no])).toEqual([
        [1, 1],
        [2, 2],
      ]);
      expect(v.exchanges.every((e) => e.chairAfter.length === 0)).toBe(true);
    }
  });
});

describe("buildCommitteeReviewView（審査の区切りを持つ議案。3月の議第28号の形）", () => {
  const ex = (
    no: number,
    part: number,
    partNo: number,
    extra: Partial<CommitteeExchange> = {}
  ): CommitteeExchange => ({
    no,
    questioner: "坂下美千代",
    questioner_title: "委員",
    points: [],
    question: `問い${no}`,
    question_is_quote: false,
    answers: [{ role: "建設部長", summary: `答弁${no}` }],
    untouched: null,
    part,
    part_no: partNo,
    ...extra,
  });
  const parts28 = record(
    {
      committee_name: "予算決算特別委員会",
      ronten_date: null,
      shinsa_dates: ["2026-03-16", "2026-03-17"],
    },
    {
      joint_bills: ["議第28号"],
      honkaigi_shitsugi: null,
      ronten_sources: [],
      points: [],
      other: undefined,
      has_ronten: false,
      method:
        "一般会計については、最初に歳出の第８款消防費を、…採決するという方法で行いたいと思いますので、御了承願います。",
      parts: [
        {
          no: 1,
          label: "第８款消防費",
          date: "2026-03-16",
          explainers: ["消防長"],
          exchange_count: 2,
          questioners: ["益田大輔", "平戸芳文"],
        },
        {
          no: 9,
          label: "一般会計全般",
          date: "2026-03-17",
          explainers: [],
          exchange_count: 1,
          questioners: ["中村匠郎"],
        },
      ],
      exchanges: [
        ex(1, 1, 1, { questioner: "益田大輔" }),
        ex(2, 1, 2, {
          questioner: "平戸芳文",
          chair: [{ position: "after", text: "款が違いますので。" }],
        }),
        ex(3, 9, 1, {
          questioner: "中村匠郎",
          chair: [{ position: "before", text: "では、次の質疑に。" }],
        }),
      ],
    }
  );

  it("注記は3文（3文目は区切りの文）、審査の方法の行は全文を「」に入れる", () => {
    const v = buildCommitteeReviewView(parts28);
    expect(v.notes).toEqual([
      COMMITTEE_REVIEW_NOTES[0],
      NO_RONTEN_NOTE,
      PARTS_NOTE,
    ]);
    expect(PARTS_NOTE).toBe(
      "この議案は、委員長が述べた審査の方法のとおり、款ごとに区切って質疑が行われました。区切りの名前は委員長の言葉のままです。"
    );
    expect(v.methodLine).toBe(
      "委員長が述べた審査の方法：「一般会計については、最初に歳出の第８款消防費を、…採決するという方法で行いたいと思いますので、御了承願います。」"
    );
    expect(v.summaryLines[1]).toBe("審査：令和8年3月16日、令和8年3月17日");
  });

  it("区切りの表：審査の日、説明した人（説明が無ければ「説明なし」）、質疑の数、尋ねた委員（「、」でつなぐだけ）、飛ぶ先", () => {
    expect(buildCommitteeReviewView(parts28).partRows).toEqual([
      {
        no: 1,
        anchorId: "committee-review-part-1",
        label: "第８款消防費",
        dateLabel: "令和8年3月16日",
        explainers: "消防長",
        countLabel: "2問",
        questioners: "益田大輔、平戸芳文",
      },
      {
        no: 9,
        anchorId: "committee-review-part-9",
        label: "一般会計全般",
        dateLabel: "令和8年3月17日",
        explainers: "説明なし",
        countLabel: "1問",
        questioners: "中村匠郎",
      },
    ]);
  });

  it("質疑は区切りごとに分け、見出しに議案の番号・区切りの名前・日・問いの数、番号は区切りの中の番号", () => {
    const v = buildCommitteeReviewView(parts28, "議第28号");
    expect(v.exchangesLabel).toBe("質疑と答弁の要約（記録の順）　3問");
    expect(v.exchangeGroups?.map((g) => g.heading)).toEqual([
      "議第28号　区切り1　第８款消防費（令和8年3月16日）　2問",
      "議第28号　区切り9　一般会計全般（令和8年3月17日）　1問",
    ]);
    // 区切りの表の名前には番号を付けない
    expect(v.partRows?.map((p) => p.label)).toEqual([
      "第８款消防費",
      "一般会計全般",
    ]);
    expect(
      v.exchangeGroups?.map((g) => g.exchanges.map((e) => [e.key, e.no]))
    ).toEqual([
      [
        [1, 1],
        [2, 2],
      ],
      [[3, 1]],
    ]);
    // 論点整理の回が無いので、論点の札は付けない
    expect(v.exchanges.every((e) => e.pointLabels.length === 0)).toBe(true);
  });

  it("区切りの見出しの番号は、渡した議案の番号（決算は「認第○号」）。番号が無い議案は、番号も頭の空きも付けない", () => {
    const heading = (billNumber: string | null) =>
      buildCommitteeReviewView(parts28, billNumber).exchangeGroups?.[0].heading;
    expect(heading("認第1号")).toBe(
      "認第1号　区切り1　第８款消防費（令和8年3月16日）　2問"
    );
    expect(heading(null)).toBe("区切り1　第８款消防費（令和8年3月16日）　2問");
  });

  it("答弁のあとの委員長の言葉は chairAfter に、記録の文字のまま「」で（前・途中には入れない）", () => {
    const v = buildCommitteeReviewView(parts28);
    expect(v.exchanges[1].chairAfter).toEqual([
      "委員長（答弁のあとに）：「款が違いますので。」",
    ]);
    expect(v.exchanges[1].chairBefore).toEqual([]);
    expect(v.exchanges[1].chairDuring).toEqual([]);
    expect(v.exchanges[2].chairBefore).toEqual([
      "委員長（問いの前に）：「では、次の質疑に。」",
    ]);
    expect(v.exchanges[2].chairAfter).toEqual([]);
  });
});

describe("buildCommitteeReviewView（令和7年3月の形）", () => {
  it("論点整理の回があって本会議の質疑の言葉が無い議案（議第12号の形）は、決めた文の行を出す", () => {
    const v = buildCommitteeReviewView(record({}, { honkaigi_shitsugi: null }));
    expect(v.summaryLines).toContain(
      "本会議の質疑：論点整理の回の記録に、本会議の質疑についての言葉はありません。"
    );
    expect(NO_HONKAIGI_SHITSUGI_LINE).toBe(
      "本会議の質疑：論点整理の回の記録に、本会議の質疑についての言葉はありません。"
    );
  });

  it("論点整理の回が無い委員会は、本会議の質疑の行を出さない", () => {
    const v = buildCommitteeReviewView(
      record(
        { ronten_date: null },
        { honkaigi_shitsugi: null, has_ronten: false, points: [] }
      )
    );
    expect(v.summaryLines.some((x) => x.startsWith("本会議の質疑"))).toBe(
      false
    );
  });

  it("注記の2文目は「この委員会は、」で始まる（委員会の名前を持たない）", () => {
    expect(NO_RONTEN_NOTE).toBe(
      "この委員会は、論点整理の回の記録が見当たらないので、論点は載せていません。質疑を記録の順に並べています。"
    );
  });

  it("採決のあとの発言は、見出し・注記・「役職：要約」。空なら出さない", () => {
    const v = buildCommitteeReviewView(
      record({}, { after: [{ role: "市長", summary: "発言の要約。" }] })
    );
    expect(v.after).toEqual({
      heading: "採決のあとの発言",
      note: "議案の審査を終えたあとの発言です。採決には関わりません。",
      lines: ["市長：発言の要約。"],
    });
    expect(
      buildCommitteeReviewView(record({}, { after: [] })).after
    ).toBeNull();
    expect(buildCommitteeReviewView(record()).after).toBeNull();
  });

  it("質疑が無い区切りは、表が「0問」「―」、質疑の所に0問の議案と同じ2行", () => {
    const ex: CommitteeExchange = {
      no: 1,
      questioner: "伊東寿充",
      questioner_title: "委員",
      points: [],
      question: "問い1",
      question_is_quote: false,
      answers: [{ role: "財政課長", summary: "答弁1" }],
      untouched: null,
      part: 8,
      part_no: 1,
    };
    const v = buildCommitteeReviewView(
      record(
        {
          committee_name: "予算決算特別委員会",
          ronten_date: null,
          shinsa_dates: ["2025-03-14", "2025-03-17"],
        },
        {
          joint_bills: ["議第40号"],
          honkaigi_shitsugi: null,
          ronten_sources: [],
          points: [],
          other: undefined,
          has_ronten: false,
          method: "方法",
          parts: [
            {
              no: 7,
              label: "第１０款災害復旧費、第１１款公債費及び第１２款予備費",
              date: "2025-03-17",
              explainers: ["農政部長", "財務部長"],
              exchange_count: 0,
              questioners: [],
              no_question:
                "御質疑はないようでありますので、以上をもちまして、質疑を終結します。",
            },
            {
              no: 8,
              label: "歳入全款",
              date: "2025-03-17",
              explainers: ["財務部長"],
              exchange_count: 1,
              questioners: ["伊東寿充"],
            },
          ],
          exchanges: [ex],
        }
      )
    );
    expect(v.partRows?.[0].countLabel).toBe("0問");
    expect(v.partRows?.[0].questioners).toBe(NO_QUESTIONER);
    expect(NO_QUESTIONER).toBe("―");
    expect(v.exchangeGroups?.[0].exchanges).toEqual([]);
    expect(v.exchangeGroups?.[0].noQuestionLines).toEqual([
      NO_QUESTION_NOTE,
      "委員長：「御質疑はないようでありますので、以上をもちまして、質疑を終結します。」",
    ]);
    expect(v.exchangeGroups?.[1].noQuestionLines).toBeNull();
    expect(v.partRows?.[1].questioners).toBe("伊東寿充");
    // 論点整理の回が無い委員会なので、本会議の質疑の行は無い
    expect(v.summaryLines.some((x) => x.startsWith("本会議の質疑"))).toBe(
      false
    );
  });
});

describe("buildCommitteeReviewView（論点整理の回が2つある一括審査。令和7年6月の議第63・68・69号の形）", () => {
  const rounds = [
    { date: "2025-06-05", bills: ["議第63号"], sources: ["まとめ5日"] },
    {
      date: "2025-06-13",
      bills: ["議第68号", "議第69号"],
      sources: ["まとめ13日"],
    },
  ];
  const base = record({}, {});
  const r = record(
    { ronten_date: "2025-06-05", shinsa_dates: ["2025-06-17"] },
    {
      joint_bills: ["議第63号", "議第68号", "議第69号"],
      ronten_sources: ["まとめ5日", "まとめ13日"],
      ronten_rounds: rounds,
      points: [
        { ...base.review.points[0], round: 1 },
        { ...base.review.points[1], round: 2 },
      ],
    }
  );

  it("回の名前は「令和7年6月5日（議第63号）」「令和7年6月13日（議第68号・議第69号）」", () => {
    expect(rontenRoundLabel(rounds[0])).toBe("令和7年6月5日（議第63号）");
    expect(rontenRoundLabel(rounds[1])).toBe(
      "令和7年6月13日（議第68号・議第69号）"
    );
  });

  it("まとめの行は、論点整理の日を2つ、議案を添えて並べる", () => {
    const v = buildCommitteeReviewView(r);
    expect(v.summaryLines[1]).toBe(
      "論点整理：令和7年6月5日（議第63号）、令和7年6月13日（議第68号・議第69号）"
    );
    expect(v.summaryLines[2]).toBe("審査：令和7年6月17日");
  });

  it("委員長のまとめは回ごとに分け、頭に日と議案。文は「」に入れるだけ", () => {
    const v = buildCommitteeReviewView(r);
    expect(v.rontenSourceGroups).toEqual([
      { heading: "令和7年6月5日（議第63号）", sources: ["「まとめ5日」"] },
      {
        heading: "令和7年6月13日（議第68号・議第69号）",
        sources: ["「まとめ13日」"],
      },
    ]);
  });

  it("論点の表に回の列を出し、論点ごとにどの回かを書く", () => {
    const v = buildCommitteeReviewView(r);
    expect(v.hasPointRounds).toBe(true);
    expect(v.points.map((p) => p.round)).toEqual([
      "令和7年6月5日（議第63号）",
      "令和7年6月13日（議第68号・議第69号）",
    ]);
  });

  it("出典の日は、2つの論点整理の日と審査の日", () => {
    expect(buildCommitteeReviewView(r).sourceText).toBe(
      "出典：高山市議会 総務環境委員会記録（令和7年6月5日、令和7年6月13日、令和7年6月17日）。高山市議会の会議録検索システムで読めます。"
    );
  });

  it("ronten_rounds を持たない審査は、回の列もまとめの分け方も無い（いままでのまま）", () => {
    const v = buildCommitteeReviewView(base);
    expect(v.hasPointRounds).toBe(false);
    expect(v.rontenSourceGroups).toBeNull();
    expect(v.points.every((p) => p.round === null)).toBe(true);
    expect(v.summaryLines[1]).toBe("論点整理：令和8年3月3日");
  });
});

describe("連合審査会・別の委員会の論点整理の回・議案の結果でない採決（令和6年12月の議第100号）", () => {
  const ex = (
    no: number,
    questioner: string,
    committee: string,
    points: number[]
  ): CommitteeExchange => ({
    no,
    questioner,
    questioner_title: "委員",
    points,
    question: `問い${no}`,
    question_is_quote: false,
    answers: [{ role: "飛騨高山プロモーション戦略部長", summary: `答え${no}` }],
    untouched: null,
    questioner_committee: committee,
  });
  const point = (
    no: number,
    committee: string,
    round: number,
    count: number
  ) => ({
    no,
    text: `論点${no}の文`,
    missing: null,
    count,
    questioners: count > 0 ? ["丸山純平"] : [],
    related: [],
    round,
    committee,
  });
  const r100 = () =>
    record(
      {
        committee_name: "産業建設委員会",
        ronten_date: "2024-12-05",
        shinsa_dates: ["2024-12-17"],
      },
      {
        joint_bills: ["議第100号"],
        honkaigi_shitsugi: "産業建設の本会議の質疑の言葉。",
        ronten_sources: ["産業建設のまとめ", "総務環境のまとめ"],
        ronten_rounds: [
          {
            date: "2024-12-05",
            bills: ["議第100号"],
            sources: ["産業建設のまとめ"],
            committee: "産業建設委員会",
            honkaigi_shitsugi: "産業建設の本会議の質疑の言葉。",
          },
          {
            date: "2024-12-05",
            bills: ["議第100号"],
            sources: ["総務環境のまとめ"],
            committee: "総務環境委員会",
            honkaigi_shitsugi: "本会議における質疑がありました。",
          },
        ],
        points: [
          point(1, "産業建設委員会", 1, 1),
          point(2, "産業建設委員会", 1, 0),
          point(3, "総務環境委員会", 2, 1),
        ],
        other: { count: 0, questioners: [] },
        exchanges: [
          ex(1, "丸山純平", "産業建設委員会", [1]),
          ex(2, "戸田柳平", "総務環境委員会", [3]),
        ],
        discussion: {
          held: true,
          quotes: ["討議を行います。"],
          statements: [
            { no: 1, speaker: "片野晶子", summary: "継続審査とすべき。" },
          ],
          closing: "以上で、委員間討議を終結します。",
        },
        results: [
          "それでは、お諮りします。本案を継続審査とすることに賛成の委員の起立を求めます。",
          "起立少数です。よって、本案を継続審査とすることは否決されました。",
          "御異議がありますので、起立により採決します。",
          "起立多数です。よって本案は原案のとおり可決すべきものと決しました。",
        ],
        result_kinds: ["継続審査の採決", "継続審査の採決", null, null],
        rengou: {
          name: "産業建設委員会総務環境委員会連合審査会",
          date: "2024-12-17",
          skipped_explanation: "理事者の説明は、…省略します。",
          no_question_words:
            "御質疑はないようですので、以上で質疑を終わります。",
        },
      }
    );

  it("まとめの行：論点整理は同じ日の2つの委員会を1つに、本会議の質疑は委員会ごと、継続審査の採決は見出しを付けて議案の結果と分ける（記録の順）", () => {
    const v = buildCommitteeReviewView(r100());
    expect(v.summaryLines).toEqual([
      "産業建設委員会",
      "論点整理：令和6年12月5日（産業建設委員会・総務環境委員会）",
      "審査：令和6年12月17日",
      "本会議の質疑（産業建設委員会の論点整理）：「産業建設の本会議の質疑の言葉。」",
      "本会議の質疑（総務環境委員会の論点整理）：「本会議における質疑がありました。」",
      "産業建設委員会での説明と質疑：「理事者の説明は、…省略します。」「御質疑はないようですので、以上で質疑を終わります。」",
      "委員間討議：「討議を行います。」",
      "継続審査とするかの採決：「それでは、お諮りします。本案を継続審査とすることに賛成の委員の起立を求めます。」「起立少数です。よって、本案を継続審査とすることは否決されました。」",
      "結果：「御異議がありますので、起立により採決します。」「起立多数です。よって本案は原案のとおり可決すべきものと決しました。」",
    ]);
  });

  it("注記の頭に連合審査会のこと。出典は記録ごと", () => {
    const v = buildCommitteeReviewView(r100());
    expect(v.notes[0]).toBe(
      "この議案の説明と質疑は、令和6年12月17日の産業建設委員会総務環境委員会連合審査会（2つの委員会の委員が出席）で行われました。同じ日の産業建設委員会では質疑は無く、委員間討議と採決が行われました。"
    );
    expect(v.notes.slice(1)).toEqual([...COMMITTEE_REVIEW_NOTES]);
    expect(v.sourceText).toBe(
      "出典：高山市議会 産業建設委員会記録（令和6年12月5日、令和6年12月17日）、総務環境委員会記録（令和6年12月5日）、産業建設委員会総務環境委員会連合審査会記録（令和6年12月17日）。高山市議会の会議録検索システムで読めます。"
    );
  });

  it("論点は委員会ごとに分け（番号は通し）、回の列は出さない。まとめは委員会ごと", () => {
    const v = buildCommitteeReviewView(r100());
    expect(v.hasPointRounds).toBe(false);
    expect(
      v.pointGroups?.map((g) => [g.heading, g.points.map((p) => p.label)])
    ).toEqual([
      ["産業建設委員会の論点整理から", ["① 論点1の文", "② 論点2の文"]],
      ["総務環境委員会の論点整理から", ["③ 論点3の文"]],
    ]);
    expect(v.points.every((p) => p.round === null)).toBe(true);
    expect(v.rontenSourceGroups?.map((g) => g.heading)).toEqual([
      "令和6年12月5日（産業建設委員会）",
      "令和6年12月5日（総務環境委員会）",
    ]);
  });

  it("やり取りに、問いをした委員の委員会の札", () => {
    const v = buildCommitteeReviewView(r100());
    expect(
      v.exchanges.map((e) => [e.questioner, e.questionerCommittee])
    ).toEqual([
      ["丸山純平委員", "産業建設委員会"],
      ["戸田柳平委員", "総務環境委員会"],
    ]);
  });

  it("連合審査会の日と委員会の審査の日が違えば「同じ日の」と書かない。討議が無ければ「採決」だけ", () => {
    const base = r100();
    const v = buildCommitteeReviewView({
      ...base,
      shinsa_dates: ["2024-12-18"],
      review: {
        ...base.review,
        discussion: { held: false, quotes: [], statements: [], closing: null },
      },
    });
    expect(v.notes[0]).toBe(
      "この議案の説明と質疑は、令和6年12月17日の産業建設委員会総務環境委員会連合審査会（2つの委員会の委員が出席）で行われました。令和6年12月18日の産業建設委員会では質疑は無く、採決が行われました。"
    );
  });

  it("同じ議案の論点整理の回が2つ（令和6年12月の議第106号）：回ごとの本会議の質疑、言葉の無い回はその旨、論点の表に回の列", () => {
    const v = buildCommitteeReviewView(
      record(
        { ronten_date: "2024-12-05", shinsa_dates: ["2024-12-13"] },
        {
          joint_bills: ["議第106号"],
          ronten_rounds: [
            {
              date: "2024-12-05",
              bills: ["議第106号"],
              sources: ["まとめ1"],
              honkaigi_shitsugi: "本会議における質疑はありませんでした。",
            },
            {
              date: "2024-12-11",
              bills: ["議第106号"],
              sources: ["まとめ2"],
              honkaigi_shitsugi: null,
            },
          ],
          points: [
            {
              no: 1,
              text: "一",
              missing: null,
              count: 1,
              questioners: ["戸田柳平"],
              related: [],
              round: 1,
            },
            {
              no: 2,
              text: "二",
              missing: null,
              count: 0,
              questioners: [],
              related: [],
              round: 2,
            },
          ],
        }
      )
    );
    expect(v.summaryLines.slice(1, 5)).toEqual([
      "論点整理：令和6年12月5日（議第106号）、令和6年12月11日（議第106号）",
      "審査：令和6年12月13日",
      "本会議の質疑（令和6年12月5日の論点整理）：「本会議における質疑はありませんでした。」",
      "本会議の質疑（令和6年12月11日の論点整理）：論点整理の回の記録に、本会議の質疑についての言葉はありません。",
    ]);
    expect(v.hasPointRounds).toBe(true);
    expect(v.pointGroups).toBeNull();
    expect(v.points.map((p) => p.round)).toEqual([
      "令和6年12月5日（議第106号）",
      "令和6年12月11日（議第106号）",
    ]);
    expect(v.notes).toEqual(COMMITTEE_REVIEW_NOTES);
  });

  it("同じ日の論点整理の回が2つ以上（令和5年12月の議第106〜108号）：本会議の質疑の行に回の議案番号を添える", () => {
    const round = (bill: string) => ({
      date: "2023-12-06",
      bills: [bill],
      sources: [bill],
      honkaigi_shitsugi: "本会議における質疑はありませんでした。",
    });
    const v = buildCommitteeReviewView(
      record(
        { ronten_date: "2023-12-06", shinsa_dates: ["2023-12-14"] },
        {
          joint_bills: ["議第106号", "議第107号", "議第108号"],
          ronten_rounds: [
            round("議第106号"),
            round("議第107号"),
            round("議第108号"),
          ],
          points: [],
        }
      )
    );
    const lines = v.summaryLines.filter((l) => l.startsWith("本会議の質疑"));
    expect(lines).toEqual([
      "本会議の質疑（令和5年12月6日の論点整理・議第106号）：「本会議における質疑はありませんでした。」",
      "本会議の質疑（令和5年12月6日の論点整理・議第107号）：「本会議における質疑はありませんでした。」",
      "本会議の質疑（令和5年12月6日の論点整理・議第108号）：「本会議における質疑はありませんでした。」",
    ]);
  });

  it("連合審査会の無い議案は、注記・出典・札・まとめの行がこれまでのまま", () => {
    const v = buildCommitteeReviewView(record());
    expect(v.notes).toEqual(COMMITTEE_REVIEW_NOTES);
    expect(v.pointGroups).toBeNull();
    expect(v.exchanges.every((e) => e.questionerCommittee === null)).toBe(true);
    expect(v.summaryLines.some((l) => l.startsWith("継続審査"))).toBe(false);
  });
});

describe("閉会中の継続審査と採決のあとの委員長の言葉（令和6年9月の議第97・98号）", () => {
  const keizoku = {
    decision: { date: "2024-09-26", text: "決した言葉" },
    chair_words: [
      { date: "2024-10-11", text: "言葉A" },
      { date: "2024-10-18", text: "言葉B" },
    ],
    vote: {
      date: "2024-12-02",
      session: "令和6年第5回定例会",
      text: "採決の言葉",
    },
  };

  it("注記の文は、データの日と会期から作る（採決の日は、審査の日と同じ年なら年を省く）", () => {
    expect(
      keizokuNote({
        decisionDate: "2024-09-26",
        shinsaDate: "2024-10-18",
        voteDate: "2024-12-02",
        voteSession: "令和6年第5回定例会",
      })
    ).toBe(
      "この議案は、令和6年9月26日の本会議で閉会中の継続審査となり、委員会の審査は閉会中の令和6年10月18日に行われました。本会議の採決は、次の会期（令和6年第5回定例会）の12月2日です。"
    );
    expect(
      keizokuNote({
        decisionDate: "2025-12-20",
        shinsaDate: "2025-12-25",
        voteDate: "2026-03-02",
        voteSession: "令和8年第1回定例会",
      })
    ).toContain("次の会期（令和8年第1回定例会）の令和8年3月2日です。");
  });

  it("継続審査の議案だけ、注記の頭に継続審査のことを書く。採決のあとの委員長の言葉は結果のすぐ下に「」で", () => {
    const view = buildCommitteeReviewView(
      record(
        { ronten_date: "2024-10-11", shinsa_dates: ["2024-10-18"] },
        { keizoku, chair_after: ["申し添えA", "申し添えB"] }
      )
    );
    expect(view.notes[0]).toBe(
      "この議案は、令和6年9月26日の本会議で閉会中の継続審査となり、委員会の審査は閉会中の令和6年10月18日に行われました。本会議の採決は、次の会期（令和6年第5回定例会）の12月2日です。"
    );
    expect(view.notes.slice(1)).toEqual(COMMITTEE_REVIEW_NOTES);
    const i = view.summaryLines.indexOf("結果：「御異議なしと認めます。」");
    expect(i).toBeGreaterThanOrEqual(0);
    expect(view.summaryLines[i + 1]).toBe(
      `${CHAIR_AFTER_HEADING}：「申し添えA」「申し添えB」`
    );
  });

  it("項目が無い議案（前からの会期）は、注記も要点の行も変わらない", () => {
    const view = buildCommitteeReviewView(record());
    expect(view.notes).toEqual(COMMITTEE_REVIEW_NOTES);
    expect(
      view.summaryLines.some((x) => x.startsWith(CHAIR_AFTER_HEADING))
    ).toBe(false);
  });
});

describe("採決のあとの協議（令和6年3月の議第39号）", () => {
  const after_vote = {
    announced: ["採決の前の言葉A。", "採決の前の言葉B。"],
    opening: "それでは、決議についてを議題とします。",
    statements: [
      {
        no: 1,
        speaker: "倉田博之",
        speaker_is_member: true,
        summary: "発言の要約1。",
      },
      { chair: true as const, text: "委員長の言葉。" },
      {
        no: 2,
        speaker: "議会事務局長",
        speaker_is_member: false,
        summary: "発言の要約2。",
      },
    ],
    decided: [
      "そういう形でよろしいでしょうか。",
      "〔「異議なし」と呼ぶ者あり〕",
    ],
    next_day: {
      date: "2024-03-22",
      words: [
        { role: "委員長", text: "申し上げます。" },
        { role: "委員長", text: "よろしくお願いいたします。" },
        { role: "市長", text: "おはようございます。" },
        { role: "市長", text: "取り組んでまいります。" },
      ],
    },
  };

  it("採決の前の言葉、始めの言葉の見出しと札、発言（委員は「委員」を付け、委員でない人は役職のまま）、決まったこと、翌日の言葉", () => {
    const view = buildCommitteeReviewView(record({}, { after_vote }));
    const av = view.afterVote;
    expect(av).not.toBeNull();
    expect(av?.announcedLine).toBe(
      "委員長（採決の前に）：「採決の前の言葉A。」「採決の前の言葉B。」"
    );
    expect(av?.badge).toBe(AFTER_VOTE_BADGE);
    expect(av?.heading).toBe("「それでは、決議についてを議題とします。」");
    expect(av?.statements).toEqual([
      { no: 1, speaker: "倉田博之委員", summary: "発言の要約1。" },
      { chair: true, text: "委員長：「委員長の言葉。」" },
      { no: 2, speaker: "議会事務局長", summary: "発言の要約2。" },
    ]);
    expect(av?.decidedHeading).toBe(AFTER_VOTE_DECIDED_HEADING);
    expect(av?.decidedLines).toEqual([
      "「そういう形でよろしいでしょうか。」",
      "〔「異議なし」と呼ぶ者あり〕",
    ]);
    expect(av?.nextDayHeading).toBe("令和6年3月22日の委員会のはじめに");
    expect(av?.nextDayLines).toEqual([
      "委員長：「申し上げます。」「よろしくお願いいたします。」",
      "市長：「おはようございます。」「取り組んでまいります。」",
    ]);
  });

  it("採決の前の言葉が無ければ、その行を出さない", () => {
    const view = buildCommitteeReviewView(
      record({}, { after_vote: { ...after_vote, announced: [] } })
    );
    expect(view.afterVote?.announcedLine).toBeNull();
  });

  it("項目が無い議案（前からの会期）は null で、要点の行と注記も変わらない", () => {
    const a = buildCommitteeReviewView(record());
    const b = buildCommitteeReviewView(record({}, { after_vote }));
    expect(a.afterVote).toBeNull();
    expect(b.summaryLines).toEqual(a.summaryLines);
    expect(b.notes).toEqual(a.notes);
    expect(b.discussion).toEqual(a.discussion);
  });
});

describe("buildCommitteeReviewView のどの議案についての問いかの札（令和5年12月の指定管理者の一括審査）", () => {
  const bills = ["議第143号", "議第144号", "議第145号"];
  const labels = {
    議第143号: "飛騨たかね工房　ほか2施設",
    議第144号: "道の駅ななもり清見",
    議第145号: "飛驒民俗村",
  };
  function ex(no: number, about?: string[]): CommitteeExchange {
    return {
      no,
      questioner: "益田大輔",
      questioner_title: "委員",
      points: [],
      question: `問い${no}`,
      question_is_quote: false,
      answers: [{ role: "商工課長", summary: `答弁${no}` }],
      untouched: null,
      ...(about ? { about_bills: about } : {}),
    };
  }
  const tagged = record(
    {},
    {
      joint_bills: bills,
      points: [],
      exchanges: [
        ex(1, ["議第145号"]),
        ex(2),
        ex(3, ["議第143号", "議第145号"]),
        ex(4, ["議第143号"]),
      ],
      about_bills: {
        labels,
        tagged: [["議第145号"], ["議第143号", "議第145号"], ["議第143号"]],
      },
    }
  );

  it("その議案のページ：この議案の札は目立つ方、ほかの議案は件名のかっこの中、札の無い問いは札なし、記録の順のまま", () => {
    const v = buildCommitteeReviewView(tagged, "議第145号");
    expect(v.exchanges.map((e) => e.key)).toEqual([1, 2, 3, 4]);
    expect(v.exchanges.map((e) => e.aboutBills)).toEqual([
      { label: "この議案（議第145号）についての問い", self: true },
      null,
      {
        label:
          "議第143号（飛騨たかね工房　ほか2施設）とこの議案（議第145号）についての問い",
        self: true,
      },
      {
        label: "議第143号（飛騨たかね工房　ほか2施設）についての問い",
        self: false,
      },
    ]);
    expect(v.aboutBillsIntro).toEqual({
      note: "この質疑は、議第143号から議第145号までの3件を一括して審査したものです。問いか答弁に議案番号か施設の名前が出ているものにだけ、どの議案についての問いかの札を付けています。札の無い問いは、全体についての問いか、どの議案についての問いかが記録の字から決まらない問いです。",
      countLine: "この議案についての問い：2（一括審査の質疑4のうち）",
    });
  });

  it("2つにまたがる問いは、ほかの議案のページでは番号を2つ並べる（控えめな方）", () => {
    const v = buildCommitteeReviewView(tagged, "議第144号");
    expect(v.exchanges[2].aboutBills).toEqual({
      label:
        "議第143号（飛騨たかね工房　ほか2施設）と議第145号（飛驒民俗村）についての問い",
      self: false,
    });
    expect(v.exchanges.every((e) => !e.aboutBills?.self)).toBe(true);
  });

  it("名指しの問いが無い議案は、0のときの言い方", () => {
    const v = buildCommitteeReviewView(tagged, "議第144号");
    expect(v.aboutBillsIntro?.countLine).toBe(
      "この議案を名指しした問いは、記録に見当たりません（3件を一括した質疑4は、下に並べています）"
    );
  });

  it("議案が分からないときは数の行を出さず、札はどれも控えめな方", () => {
    const v = buildCommitteeReviewView(tagged);
    expect(v.aboutBillsIntro?.countLine).toBeNull();
    expect(v.exchanges[0].aboutBills?.self).toBe(false);
  });

  it("札の無い審査は、前のまま（札も説明も無い）", () => {
    const v = buildCommitteeReviewView(record(), "議第19号");
    expect(v.aboutBillsIntro).toBeNull();
    expect(v.exchanges.every((e) => e.aboutBills === null)).toBe(true);
  });

  it("続き番号でない一括審査は「、」でつなぐ", () => {
    const v = buildCommitteeReviewView(
      record(
        {},
        {
          joint_bills: ["議第130号", "議第132号"],
          exchanges: [ex(1, ["議第130号"])],
          about_bills: {
            labels: { 議第130号: "A", 議第132号: "B" },
            tagged: [["議第130号"]],
          },
        }
      ),
      "議第132号"
    );
    expect(v.aboutBillsIntro?.note).toMatch(
      /^この質疑は、議第130号、議第132号の2件を一括して審査したものです。/
    );
  });

  it("委員間討議の〔…〕の行は「」に入れず、記録の字のまま（「省略」の言葉は足さない）", () => {
    const v = buildCommitteeReviewView(
      record(
        {},
        {
          discussion: {
            held: false,
            quotes: [
              "本案について、委員間討議の申出はありませんか。",
              "〔「なし」と呼ぶ者あり〕",
            ],
            statements: [],
            closing: null,
          },
        }
      )
    );
    const line = v.summaryLines.find((x) => x.startsWith("委員間討議："));
    expect(line).toBe(
      "委員間討議：「本案について、委員間討議の申出はありませんか。」〔「なし」と呼ぶ者あり〕"
    );
    expect(v.summaryLines.join("")).not.toContain("省略");
  });
});

describe("討議をするかを起立で決めた所（令和5年9月の議第83号・認第1号・認第5号。2026-12-18）", () => {
  const statements = [
    { no: 1, speaker: "坂下美千代", summary: "申出の要約。" },
    { chair: true as const, text: "委員長の言葉。" },
    {
      no: 2,
      speaker: "西本泰輝",
      summary: "副委員長の要約。",
      speaker_title: "副委員長" as const,
    },
  ];
  const held = record(
    {},
    {
      discussion: {
        held: true,
        quotes: ["それでは、これより委員間討議を行います。"],
        statements: [{ no: 1, speaker: "倉田博之", summary: "討議の要約。" }],
        closing: "御意見は尽きたようですので、委員間討議を終了します。",
        proposal: {
          statements,
          standing: [
            "賛成の方の起立を求めます。",
            "〔賛成者起立〕",
            "起立多数です。よって、委員間討議を行います。",
          ],
          result: "held",
        },
      },
    }
  );
  const notHeld = (result: string) =>
    record(
      {},
      {
        discussion: {
          held: false,
          quotes: [],
          statements: [],
          closing: null,
          proposal: {
            statements,
            standing: ["起立を求めます。", "〔賛成者起立〕", result],
            result: "not_held",
          },
        },
      }
    );

  it("塊：見出し「委員間討議の申出」と1文、記録の順の発言（副委員長は「副委員長」）と委員長の言葉、終わりに「起立：」", () => {
    const v = buildCommitteeReviewView(held);
    expect(PROPOSAL_HEADING).toBe("委員間討議の申出");
    expect(PROPOSAL_NOTE).toBe(
      "委員間討議をするかどうかを、起立で決めています。"
    );
    expect(v.proposal).toEqual({
      heading: "委員間討議の申出",
      note: "委員間討議をするかどうかを、起立で決めています。",
      statements: [
        { no: 1, speaker: "坂下美千代委員", summary: "申出の要約。" },
        { chair: true, text: "委員長：「委員長の言葉。」" },
        { no: 2, speaker: "西本泰輝副委員長", summary: "副委員長の要約。" },
      ],
      standingLine:
        "起立：「賛成の方の起立を求めます。」〔賛成者起立〕「起立多数です。よって、委員間討議を行います。」",
    });
  });

  it("討議をした議案（議第83号）：まとめの行は「委員間討議：」の始めの言葉のまま。委員間討議の塊も出る", () => {
    const v = buildCommitteeReviewView(held);
    expect(v.summaryLines).toContain(
      "委員間討議：「それでは、これより委員間討議を行います。」"
    );
    expect(v.discussion?.statements).toEqual([
      { no: 1, speaker: "倉田博之委員", summary: "討議の要約。" },
    ]);
  });

  it("討議をしなかった議案（認第1号・認第5号）：まとめの行の「委員間討議：」に結果の言葉を記録の字のまま「」で。委員間討議の塊は出さない", () => {
    for (const words of [
      "賛成が少数でありますので、この論点での委員間討議は却下をさせていただきますので、お願いいたします。",
      "少数ですので、委員間討議を省略させていただきます。",
    ]) {
      const v = buildCommitteeReviewView(notHeld(words));
      const lines = v.summaryLines.filter((x) => x.startsWith("委員間討議："));
      expect(lines).toEqual([`委員間討議：「${words}」`]);
      expect(v.discussion).toBeNull();
      expect(v.proposal?.standingLine).toBe(
        `起立：「起立を求めます。」〔賛成者起立〕「${words}」`
      );
      expect(v.summaryLines.join("")).not.toMatch(/行わない|却下された/);
    }
  });

  it("区切りのある議案（認第1号）も、全体の欄（まとめの行）に出る", () => {
    const v = buildCommitteeReviewView(
      record(
        { ronten_date: null, shinsa_dates: ["2023-09-20", "2023-09-21"] },
        {
          ...notHeld("少数です。").review,
          has_ronten: false,
          ronten_sources: [],
          honkaigi_shitsugi: null,
          points: [],
          method: "款ごとに審査します。",
          parts: [
            {
              no: 1,
              label: "歳入",
              date: "2023-09-20",
              explainers: [],
              exchange_count: 0,
              questioners: [],
              no_question: "質疑はありませんか。",
            },
          ],
          exchanges: [],
        }
      )
    );
    expect(v.partRows).not.toBeNull();
    expect(v.summaryLines).toContain("委員間討議：「少数です。」");
    expect(v.proposal?.heading).toBe("委員間討議の申出");
  });

  it("持たない審査は proposal が null で、ほかは前のまま", () => {
    const a = buildCommitteeReviewView(record());
    expect(a.proposal).toBeNull();
    const { proposal: _, ...rest } = held.review.discussion;
    const b = buildCommitteeReviewView(
      record({}, { ...held.review, discussion: rest })
    );
    const c = buildCommitteeReviewView(held);
    expect(b.proposal).toBeNull();
    expect({ ...c, proposal: null }).toEqual(b);
  });
});

describe("採決のあとの協議を広げた形（令和5年9月の議第103号。2026-12-18）", () => {
  const after_vote = {
    announced: ["採決した後にその話を進めたいと思います。"],
    opening:
      "要望的な意見をするということで決めたいと思いますが、よろしいですか。",
    statements: [
      {
        no: 1,
        speaker: "中筬博之",
        speaker_is_member: true,
        summary: "要約1。",
      },
      {
        no: 2,
        speaker: "西本泰輝",
        speaker_is_member: true,
        summary: "要約2。",
        speaker_title: "副委員長" as const,
      },
    ],
    decided: [
      "よろしいですか。",
      "〔「異議なし」と呼ぶ者あり〕",
      "さよう決します。",
    ],
    conveyed: {
      date: "2023-09-19",
      words: ["理事者に申し上げます。お願いしたいと思います。"],
    },
  };

  it("札は「採決のあとの協議」のまま。副委員長の札は「副委員長」。決まったことの下に「委員長から理事者へ（同じ日）」と言葉を「」で。翌日の塊は出さない", () => {
    const v = buildCommitteeReviewView(
      record({ shinsa_dates: ["2023-09-19"] }, { after_vote })
    );
    const av = v.afterVote;
    expect(av?.badge).toBe("採決のあとの協議");
    expect(av?.statements).toEqual([
      { no: 1, speaker: "中筬博之委員", summary: "要約1。" },
      { no: 2, speaker: "西本泰輝副委員長", summary: "要約2。" },
    ]);
    expect(AFTER_VOTE_CONVEYED_HEADING).toBe("委員長から理事者へ（同じ日）");
    expect(av?.conveyed).toEqual({
      heading: "委員長から理事者へ（同じ日）",
      lines: ["「理事者に申し上げます。お願いしたいと思います。」"],
    });
    expect(av?.nextDayHeading).toBeNull();
    expect(av?.nextDayLines).toEqual([]);
    expect(JSON.stringify(v)).not.toContain("附帯決議");
  });

  it("委員間討議の中の副委員長の発言も「副委員長」", () => {
    const v = buildCommitteeReviewView(
      record(
        {},
        {
          discussion: {
            held: true,
            quotes: ["委員間討議を行います。"],
            statements: [
              { no: 1, speaker: "中筬博之", summary: "討議1。" },
              {
                no: 2,
                speaker: "西本泰輝",
                summary: "討議2。",
                speaker_title: "副委員長",
              },
            ],
            closing: null,
          },
        }
      )
    );
    expect(v.discussion?.statements).toEqual([
      { no: 1, speaker: "中筬博之委員", summary: "討議1。" },
      { no: 2, speaker: "西本泰輝副委員長", summary: "討議2。" },
    ]);
  });

  it("理事者への言葉が無い議案（議第39号）は conveyed が null", () => {
    const { conveyed: _, ...rest } = after_vote;
    const v = buildCommitteeReviewView(record({}, { after_vote: rest }));
    expect(v.afterVote?.conveyed).toBeNull();
  });
});

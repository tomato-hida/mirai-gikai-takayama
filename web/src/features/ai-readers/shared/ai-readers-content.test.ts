import { describe, expect, it } from "vitest";
import {
  ABOUT_BILLS_READING_LINE,
  type AiReadersSessionEntrance,
  aboutBillsLine,
  afterVoteReadingLine,
  buildAiReadersDocument,
  committeeReviewCountsLine,
  MEMBER_ENTRANCES_HEADING,
  MEMBER_READING_LINES,
  PETITION_READING_LINE,
  PROPOSAL_READING_LINE,
  petitionLine,
  proposalLine,
  SESSION_ENTRANCES_HEADING,
  splitLineByUrl,
  toAiReadersMarkdown,
} from "./ai-readers-content";
import { latestJapanDate } from "./latest-japan-date";

const PROD_URL = "https://mirai-gikai-takayama.vercel.app";

describe("buildAiReadersDocument", () => {
  it("会期名を1行に1つ、字下げした「・」で並べ、最終更新日を ○年○月○日 で差し込む", () => {
    const doc = buildAiReadersDocument({
      sessionNames: ["会期A", "会期B"],
      lastUpdated: { year: 2026, month: 12, day: 2 },
      committeeReviewCount: 0,
      webUrl: PROD_URL,
      sessionEntrances: [],
    });
    expect(doc.sections[0].lines.slice(2, 5)).toEqual([
      "・入っているのは、次の会期です。最終更新は2026年12月2日です。",
      "　・会期A",
      "　・会期B",
    ]);
    expect(doc.sections[0].lines[5]).toBe(
      "・答弁と委員会の質疑の要約は AI が作り、載せる前に、別の AI が会議録や委員会記録と並べてすべて読んで直しています。数字は機械で照らしています。運営者がすべてを原本と照らしたわけではありません。"
    );
  });

  it("会期が無いときは、一覧の所に「（まだ会期がありません）」と出す", () => {
    const doc = buildAiReadersDocument({
      sessionNames: [],
      lastUpdated: null,
      committeeReviewCount: 0,
      webUrl: PROD_URL,
      sessionEntrances: [],
    });
    expect(doc.sections[0].lines.slice(2, 4)).toEqual([
      "・入っているのは、次の会期です。最終更新は（不明）です。",
      "　（まだ会期がありません）",
    ]);
  });

  it("「このサイトについて」と「人に伝えるとき」の1行目（2026-12-12 の文）", () => {
    const doc = buildAiReadersDocument({
      sessionNames: [],
      lastUpdated: null,
      committeeReviewCount: 0,
      webUrl: PROD_URL,
      sessionEntrances: [],
    });
    const first = (heading: string) =>
      doc.sections.find((s) => s.heading === heading)?.lines[0];
    expect(first("このサイトについて")).toBe(
      "・高山市や高山市議会の公式サイトではありません。政党が運営するものでもありません。個人が、市議会の公表資料をもとに作ったまとめです。"
    );
    // 1行目のすぐ下に、高山市議会の公式サイトの住所
    expect(doc.sections[0].lines[1]).toBe(
      "・高山市議会の公式サイトは、このサイトとは別にあります：https://www.city.takayama.lg.jp/gikai/index.html"
    );
    expect(first("人に伝えるとき")).toBe(
      "・内容を引用するときは、各ページの「出典」にある市の資料（提出議案の資料、一般質問通告書、会議録、委員会記録）を示してください。"
    );
  });

  it("どの行も「・」で始まる（会期の一覧の行は、字下げの「　・」）", () => {
    const doc = buildAiReadersDocument({
      sessionNames: ["会期A"],
      lastUpdated: null,
      committeeReviewCount: 4,
      webUrl: PROD_URL,
      sessionEntrances: [],
    });
    for (const line of doc.sections.flatMap((s) => s.lines)) {
      expect(line.startsWith("・") || line.startsWith("　・")).toBe(true);
    }
  });
});

describe("委員会の審査の読み方", () => {
  it("委員会の審査が0件なら節ごと出さない", () => {
    const doc = buildAiReadersDocument({
      sessionNames: [],
      lastUpdated: null,
      committeeReviewCount: 0,
      webUrl: PROD_URL,
      sessionEntrances: [],
    });
    expect(doc.sections.map((s) => s.heading)).toEqual([
      "このサイトについて",
      "書いてあることの読み方",
      "令和7年以前の会期について",
      "入っていないもの",
      "人に伝えるとき",
    ]);
  });

  it("1件以上なら「書いてあることの読み方」と「令和7年以前の会期について」の間に出し、件数を差し込む", () => {
    const doc = buildAiReadersDocument({
      sessionNames: [],
      lastUpdated: null,
      committeeReviewCount: 4,
      webUrl: PROD_URL,
      sessionEntrances: [],
    });
    expect(doc.sections.map((s) => s.heading)).toEqual([
      "このサイトについて",
      "書いてあることの読み方",
      "委員会の審査の読み方",
      "令和7年以前の会期について",
      "入っていないもの",
      "人に伝えるとき",
    ]);
    // 採決のあとの協議の行は、そういう議案がある会期があるときだけ（2026-12-18）。ここは会期ごとの入口が空なので出ない
    expect(doc.sections[2].lines).toHaveLength(25);
    // 連合審査会の読み方（令和6年12月の議第100号）と、継続審査とするかの採決の読み方
    expect(doc.sections[2].lines).toContain(
      "・2つの委員会の連合審査会で説明と質疑が行われた議案（令和6年12月の議第100号）は、連合審査会の質疑を、付託された委員会の審査の欄に載せ、問いをした委員の名前のそばに、その委員の委員会を書いています。付託された委員会では質疑は無く、委員間討議と採決が行われました。論点は、2つの委員会の論点整理から、委員会ごとに分けて載せています。"
    );
    expect(doc.sections[2].lines).toContain(
      "・継続審査とするかの採決が行われた議案は、その採決の結果を「継続審査とするかの採決」として、議案の結果とは分けて載せています。"
    );
    expect(doc.sections[2].lines[2]).toBe(
      "・論点は、委員会が審査の前に行う論点整理での委員長のまとめから、このサイトが切り出したものです。言葉は委員長の言葉のままで、まとめの全文も載せています。問いと答弁は要約です。委員は氏名を、答弁した人は役職だけを書いています。"
    );
    expect(doc.sections[2].lines[0]).toBe(
      "・議案のページの「委員会の審査」は、高山市議会の委員会記録をもとにしています。この欄がある議案は、入っている議案0件のうち、いまは4件です。"
    );
    // 質疑が0問の議案の行は、「質疑は記録に見当たらない」の行のあと
    expect(doc.sections[2].lines[4]).toMatch(
      /^・「質疑は記録に見当たらない」は/
    );
    expect(doc.sections[2].lines[5]).toBe(
      "・質疑が「0問」の議案は、審査の回の記録に、委員の質疑が無かった議案です。理事者の説明と採決は行われています。"
    );
    expect(doc.sections[2].lines[6]).toBe(
      "・予算決算特別委員会と、自治基本条例等及び総合計画に関する特別委員会は、論点整理の回の記録が見当たらないので、論点は載せていません。質疑を記録の順に並べています。"
    );
    // 質疑の途中の委員長の言葉の行は、予算決算特別委員会の行のあと
    expect(doc.sections[2].lines[7]).toBe(
      "・質疑の所に「委員長（問いの前に）」「委員長（問いの途中で）」とあるのは、質疑の途中で、委員長が委員に言った言葉です。記録の文字のままです。"
    );
    // 委員間討議の中の委員長の言葉の行は、質疑の途中の委員長の言葉の行のあと
    expect(doc.sections[2].lines[8]).toBe(
      "・委員間討議の所に「委員長：」とあるのも、討議の途中や終わりに、委員長が言った言葉です。記録の文字のままです。"
    );
    // 審査の区切り（令和8年3月の議第28号、令和7年3月の議第40号）の4行は、委員間討議の委員長の言葉の行のあと
    expect(doc.sections[2].lines.slice(9, 13)).toEqual([
      "・予算決算特別委員会の当初予算（令和8年3月の議第28号、令和7年3月の議第40号）は、委員長が審査の初めに述べた方法のとおり、款ごとに区切って質疑が行われました。区切りの名前は委員長の言葉のままで、区切りごとに、質疑を記録の順に並べています。",
      "・区切りの表の「説明した人」は、その区切りの初めに説明した理事者の役職です。説明の中身は要約していません。",
      "・答弁を待たせて、あとで答えたときは、記録の順のまま、答えが出た所のやり取りに置いています。そのため、問いとは別の話の答弁が並ぶことがあります。どの問いへの答えかは、その答弁の初めに書いています。前の答弁を、あとで訂正・補足したときも同じです。",
      "・「委員長（答弁のあとに）」とあるのは、答弁のあとで、委員長が質疑の範囲について言った言葉です。記録の文字のままです。",
    ]);
    // 答弁の前・答弁の途中の委員長の言葉の行（令和7年9月の認第1号から）は、答弁のあとの委員長の言葉の行のあと
    expect(doc.sections[2].lines[13]).toBe(
      "・「委員長（答弁の前に）」「委員長（答弁の途中で）」は、問いのあとや、2つの答弁のあいだに委員長が述べた言葉です。記録の文字のまま載せています。"
    );
    // 採決のあとの発言の行は、答弁の前・答弁の途中の委員長の言葉の行のあと
    expect(doc.sections[2].lines[14]).toBe(
      "・採決のあとに理事者が発言したときは、結果の下に「採決のあとの発言」として載せています。"
    );
    // 伏せ字の行は、はい・いいえの行のあと
    expect(doc.sections[2].lines[15]).toMatch(
      /^・「はい・いいえでは答えていない」は/
    );
    expect(doc.sections[2].lines[16]).toBe(
      "・記録で伏せ字になっている所は、そう書いています。中身は書いていません。"
    );
    expect(doc.sections[2].lines[17]).toBe(
      "・上のメニューの「委員会」は、この欄がある議案の一覧です。質疑の数は、委員の問いと、それへの答弁の組を1問と数えています。"
    );
    expect(doc.sections[2].lines.slice(18)).toEqual([
      "・一括して審査された議案は、同じ論点と質疑を、それぞれの議案のページに出しています。質疑の数（○問）は、まとまりで1回だけ数えています。議案の数（○件）は1件ずつ数えています。",
      "・一括して審査された議案で、論点整理が議案によって別の日に行われたときは、委員長のまとめを日ごとに載せ、論点の表に、どの日の論点かを書いています。",
      "・2つの委員会の連合審査会で説明と質疑が行われた議案（令和6年12月の議第100号）は、連合審査会の質疑を、付託された委員会の審査の欄に載せ、問いをした委員の名前のそばに、その委員の委員会を書いています。付託された委員会では質疑は無く、委員間討議と採決が行われました。論点は、2つの委員会の論点整理から、委員会ごとに分けて載せています。",
      "・継続審査とするかの採決が行われた議案は、その採決の結果を「継続審査とするかの採決」として、議案の結果とは分けて載せています。",
      // 閉会中の継続審査の行（2026-12-16。令和6年9月の議第97・98号）
      "・閉会中の継続審査になった議案は、上程された会期に載せています（委員会の審査の日と本会議の採決の日が、次の会期のものでも）。",
      // 採決のあとの協議の行（2026-12-17。令和6年3月の議第39号）は、2026-12-18 から、そういう議案があるときだけ（下のテスト）
      "・委員間討議は、委員の発言の要約です。発言した委員が言ったことだけを書いています。賛成、反対は、委員が自分でそう言ったときだけ書いています。",
      // 別の日の委員会での答弁の訂正の行（2026-12-13）は、節の終わり
      "・審査のあと、別の日の委員会で答弁が訂正されたときは、もとのやり取りに、その日の答弁として足し、上に「○年○月○日の委員会での答弁」と書いています。もとの答弁の要約は、訂正の前の記録のままです。",
    ]);
  });
});

describe("toAiReadersMarkdown", () => {
  it("見出しに # を付け、行はそのまま出す", () => {
    const md = toAiReadersMarkdown({
      title: "題",
      intro: "前書き",
      sections: [
        { heading: "見出し1", lines: ["・一", "・二"] },
        { heading: "見出し2", lines: ["・三"] },
      ],
    });
    expect(md).toBe(
      "# 題\n\n前書き\n\n## 見出し1\n\n・一\n・二\n\n## 見出し2\n\n・三\n"
    );
  });
});

describe("latestJapanDate", () => {
  it("いちばん新しい時刻を日本時間の日付にする（UTC では前の日）", () => {
    expect(
      latestJapanDate([
        "2026-11-30T00:00:00+00:00",
        "2026-12-02T15:30:00+00:00",
        "2026-12-01T10:00:00+00:00",
      ])
    ).toEqual({ year: 2026, month: 12, day: 3 });
  });

  it("空なら null", () => {
    expect(latestJapanDate([])).toBeNull();
    expect(latestJapanDate(["not a date"])).toBeNull();
  });
});

describe("令和7年以前の会期について（2026-12-16、令和6年12月を入れたあとも本当の文に）", () => {
  it("いまの任期の分を入れていること、補正予算書の細目を入れていないこと", () => {
    const doc = buildAiReadersDocument({
      sessionNames: [],
      lastUpdated: null,
      committeeReviewCount: 0,
      webUrl: PROD_URL,
      sessionEntrances: [],
    });
    const sec = doc.sections.find(
      (s) => s.heading === "令和7年以前の会期について"
    );
    expect(sec?.lines.slice(0, 2)).toEqual([
      "・令和7年以前の会期は、いまの議員の任期（令和5年5月から）の分を入れています。入っている会期は、上の一覧のとおりです。",
      "・令和7年以前の予算と決算の議案は、市の「提出議案の概要」「当初予算の概要」と会議録から作っています。予算書・補正予算書・決算書の細目（事業ごとの金額、継続費、債務負担行為、地方債など）は入れていません。",
    ]);
  });
});

describe("会期ごとの入口", () => {
  const entrance = (
    over: Partial<AiReadersSessionEntrance>
  ): AiReadersSessionEntrance => ({
    name: "会期",
    slug: "slug",
    billCount: 0,
    questionerCount: 0,
    committeeReviewBillCount: 0,
    committeeReviewExchangeCount: 0,
    committeeReviewZeroQuestionBillCount: 0,
    committeeReviewPointCount: 0,
    committeeReviewMissingPointCount: 0,
    committeeReviewNoRontenBillCount: 0,
    ...over,
  });
  const build = (entrances: AiReadersSessionEntrance[], webUrl = PROD_URL) =>
    buildAiReadersDocument({
      sessionNames: ["令和8年第5回定例会", "令和8年第6回定例会"],
      lastUpdated: null,
      committeeReviewCount: 3,
      webUrl,
      sessionEntrances: entrances,
    });

  it("「このサイトについて」（入っている会期の一覧）のすぐ次の節に、文言どおり、本番の形の URL で並べる", () => {
    const doc = build([
      entrance({
        name: "令和8年第6回定例会",
        slug: "reiwa8-12-teireikai",
        billCount: 24,
        questionerCount: 15,
        committeeReviewBillCount: 17,
        committeeReviewExchangeCount: 142,
      }),
      entrance({
        name: "令和8年第5回定例会",
        slug: "reiwa8-09-teireikai",
        billCount: 33,
        questionerCount: 14,
        committeeReviewBillCount: 21,
        committeeReviewExchangeCount: 98,
      }),
    ]);
    expect(doc.sections.map((s) => s.heading).slice(0, 3)).toEqual([
      "このサイトについて",
      SESSION_ENTRANCES_HEADING,
      "書いてあることの読み方",
    ]);
    expect(doc.sections[1].lines).toEqual([
      "会期ごとのページの URL です。知りたい会期のページを開くと、そこから議案や質問の1件ずつのページへ進めます。",
      "委員会の審査の一覧には、議案ごとに、論点の数、質疑の数、尋ねた委員、委員間討議があったかが並んでいます。",
      "・令和8年第6回定例会",
      "　議案（24件）：https://mirai-gikai-takayama.vercel.app/sessions/reiwa8-12-teireikai/bills",
      "　一般質問（15人）：https://mirai-gikai-takayama.vercel.app/sessions/reiwa8-12-teireikai/questions",
      "　委員会の審査（議案17件・質疑142問）：https://mirai-gikai-takayama.vercel.app/sessions/reiwa8-12-teireikai/committee-reviews",
      "・令和8年第5回定例会",
      "　議案（33件）：https://mirai-gikai-takayama.vercel.app/sessions/reiwa8-09-teireikai/bills",
      "　一般質問（14人）：https://mirai-gikai-takayama.vercel.app/sessions/reiwa8-09-teireikai/questions",
      "　委員会の審査（議案21件・質疑98問）：https://mirai-gikai-takayama.vercel.app/sessions/reiwa8-09-teireikai/committee-reviews",
      "市長が一般質問と委員会で答えた答弁の要約を、会期ごとに並べたページ：https://mirai-gikai-takayama.vercel.app/mayor",
      "すべてのページの URL は、サイトマップ（https://mirai-gikai-takayama.vercel.app/sitemap.xml）にあります。",
      "検索は、/search?q= のあとに言葉を付けた URL で引けます。言葉を空白で区切ると、全部の言葉が入ったものを探します。出るのは、議案と一般質問のそれぞれ50件までで、それより多く当たったときは、当たった件数も書いています。もれなく調べるときは、会期ごとのページから見てください。",
    ]);
  });

  it("会期に無いもの（0）の行は出さない", () => {
    const doc = build([
      entrance({ name: "臨時会", slug: "rinji", billCount: 2 }),
      entrance({
        name: "定例会",
        slug: "teirei",
        billCount: 10,
        questionerCount: 3,
      }),
    ]);
    const lines = doc.sections[1].lines;
    expect(lines.slice(2, -3)).toEqual([
      "・臨時会",
      `　議案（2件）：${PROD_URL}/sessions/rinji/bills`,
      "・定例会",
      `　議案（10件）：${PROD_URL}/sessions/teirei/bills`,
      `　一般質問（3人）：${PROD_URL}/sessions/teirei/questions`,
    ]);
    expect(lines.join("\n")).not.toMatch(/committee-reviews/);
  });

  it("URL の末尾の / は付けない", () => {
    const doc = build([entrance({ slug: "s", billCount: 1 })], `${PROD_URL}/`);
    expect(doc.sections[1].lines).toContain(
      `　議案（1件）：${PROD_URL}/sessions/s/bills`
    );
    expect(doc.sections[1].lines.at(-2)).toBe(
      `すべてのページの URL は、サイトマップ（${PROD_URL}/sitemap.xml）にあります。`
    );
  });

  it("委員会の審査の読み方の1行目の全体の議案の数は、会期ごとの議案の数の和", () => {
    const doc = build([
      entrance({ slug: "a", billCount: 24, committeeReviewBillCount: 17 }),
      entrance({ slug: "b", billCount: 33 }),
      entrance({ slug: "c", billCount: 2 }),
    ]);
    const review = doc.sections.find(
      (s) => s.heading === "委員会の審査の読み方"
    );
    expect(review?.lines[0]).toBe(
      "・議案のページの「委員会の審査」は、高山市議会の委員会記録をもとにしています。この欄がある議案は、入っている議案59件のうち、いまは3件です。"
    );
  });

  it("委員会の審査の行の下に、会期ごとの集計（0問の議案・論点のうち質疑が記録に見当たらないもの）を出す", () => {
    const doc = build([
      entrance({
        name: "令和6年第5回定例会",
        slug: "reiwa6-12-teireikai",
        committeeReviewBillCount: 33,
        committeeReviewExchangeCount: 300,
        committeeReviewZeroQuestionBillCount: 9,
        committeeReviewPointCount: 46,
        committeeReviewMissingPointCount: 5,
        committeeReviewNoRontenBillCount: 8,
      }),
    ]);
    const lines = doc.sections[1].lines;
    const i = lines.indexOf(
      `　委員会の審査（議案33件・質疑300問）：${PROD_URL}/sessions/reiwa6-12-teireikai/committee-reviews`
    );
    expect(i).toBeGreaterThan(0);
    expect(lines[i + 1]).toBe(
      "　　うち質疑が0問の議案は9件（説明と採決は行われています）。論点整理で出た論点46のうち、質疑が記録に見当たらないものは5（論点整理の記録が無い委員会の議案は、論点の数に入れていません）。"
    );
  });

  it("会期ごとの集計：数が0の項目は出さない。論点整理の記録が無い委員会の議案が無ければ、その断りも出さない", () => {
    const base = {
      committeeReviewZeroQuestionBillCount: 0,
      committeeReviewPointCount: 0,
      committeeReviewMissingPointCount: 0,
      committeeReviewNoRontenBillCount: 0,
    };
    expect(committeeReviewCountsLine(base)).toBeNull();
    expect(
      committeeReviewCountsLine({
        ...base,
        committeeReviewPointCount: 1,
      })
    ).toBe("　　論点整理で出た論点1のうち、質疑が記録に見当たらないものは0。");
    expect(
      committeeReviewCountsLine({
        ...base,
        committeeReviewZeroQuestionBillCount: 2,
        committeeReviewNoRontenBillCount: 2,
      })
    ).toBe("　　うち質疑が0問の議案は2件（説明と採決は行われています）。");
    // 委員会の審査が無い会期は、委員会の審査の行も集計の行も出さない
    const doc = build([
      entrance({
        slug: "x",
        billCount: 3,
        committeeReviewZeroQuestionBillCount: 1,
      }),
    ]);
    expect(doc.sections[1].lines.join("\n")).not.toMatch(/質疑が0問/);
  });

  it("会期が無ければ節ごと出さない", () => {
    expect(build([]).sections.map((s) => s.heading)).not.toContain(
      SESSION_ENTRANCES_HEADING
    );
  });

  it("/llms.txt では URL を文字のまま出す", () => {
    const md = toAiReadersMarkdown(
      build([entrance({ slug: "s", billCount: 1 })])
    );
    expect(md).toContain(`## 会期ごとの入口\n\n会期ごとのページの URL です。`);
    expect(md).toContain(`　議案（1件）：${PROD_URL}/sessions/s/bills\n`);
  });
});

describe("splitLineByUrl", () => {
  it("URL の所だけを分け、全角の括弧閉じの前で終える", () => {
    expect(
      splitLineByUrl(
        `すべてのページの URL は、サイトマップ（${PROD_URL}/sitemap.xml）にあります。`
      )
    ).toEqual([
      { text: "すべてのページの URL は、サイトマップ（", isUrl: false },
      { text: `${PROD_URL}/sitemap.xml`, isUrl: true },
      { text: "）にあります。", isUrl: false },
    ]);
    expect(
      splitLineByUrl(`　議案（1件）：${PROD_URL}/sessions/s/bills`)
    ).toEqual([
      { text: "　議案（1件）：", isUrl: false },
      { text: `${PROD_URL}/sessions/s/bills`, isUrl: true },
    ]);
    expect(splitLineByUrl("・URL の無い行")).toEqual([
      { text: "・URL の無い行", isUrl: false },
    ]);
  });
});

describe("どの議案についての問いかの札の1行（2026-12-18、令和5年 第3段階）", () => {
  const base: AiReadersSessionEntrance = {
    name: "令和5年第5回定例会（12月定例会）",
    slug: "reiwa5-12-teireikai",
    billCount: 72,
    questionerCount: 16,
    committeeReviewBillCount: 69,
    committeeReviewExchangeCount: 256,
    committeeReviewZeroQuestionBillCount: 3,
    committeeReviewPointCount: 84,
    committeeReviewMissingPointCount: 25,
    committeeReviewNoRontenBillCount: 6,
  };
  const doc = (entrances: AiReadersSessionEntrance[]) =>
    toAiReadersMarkdown(
      buildAiReadersDocument({
        sessionNames: ["令和5年第5回定例会（12月定例会）"],
        lastUpdated: null,
        committeeReviewCount: 69,
        webUrl: PROD_URL,
        sessionEntrances: entrances,
      })
    );

  it("札がある会期だけ、委員会の審査の行の下に1行。読み方の節にも札の意味", () => {
    const e = {
      ...base,
      committeeReviewAboutBills: {
        groupCount: 2,
        billCount: 47,
        unnamedBillCount: 24,
      },
    };
    expect(aboutBillsLine(e)).toBe(
      "　　一括審査のうち、問いごとに議案の札を付けたもの：2まとまり（47議案）。そのうち、名指しの問いが記録に見当たらない議案：24。"
    );
    const md = doc([e]);
    expect(md).toContain(aboutBillsLine(e) as string);
    expect(md).toContain(ABOUT_BILLS_READING_LINE);
    const lines = md.split("\n");
    const i = lines.findIndex((x) => x.startsWith("　委員会の審査（議案69件"));
    expect(lines[i + 2]).toBe(aboutBillsLine(e));
  });

  it("札が無い会期（項目なし・null）には何も足さない（0とも出さない）", () => {
    expect(aboutBillsLine(base)).toBeNull();
    expect(
      aboutBillsLine({ ...base, committeeReviewAboutBills: null })
    ).toBeNull();
    const md = doc([base, { ...base, committeeReviewAboutBills: null }]);
    expect(md).not.toContain("議案の札");
    expect(md).not.toContain(ABOUT_BILLS_READING_LINE);
  });
});

describe("討議をするかを起立で決めた議案の1行と、採決のあとの協議の行（2026-12-18、令和5年 第7段階）", () => {
  const r509: AiReadersSessionEntrance = {
    name: "令和5年第4回定例会（9月定例会）",
    slug: "reiwa5-09-teireikai",
    billCount: 37,
    questionerCount: 16,
    committeeReviewBillCount: 25,
    committeeReviewExchangeCount: 527,
    committeeReviewZeroQuestionBillCount: 1,
    committeeReviewPointCount: 11,
    committeeReviewMissingPointCount: 4,
    committeeReviewNoRontenBillCount: 12,
    committeeReviewProposal: { billCount: 3, heldCount: 1, notHeldCount: 2 },
    committeeReviewAfterVoteBills: ["議第103号"],
  };
  const r603: AiReadersSessionEntrance = {
    name: "令和6年第1回定例会（3月定例会）",
    slug: "reiwa6-03-teireikai",
    billCount: 62,
    questionerCount: 18,
    committeeReviewBillCount: 40,
    committeeReviewExchangeCount: 900,
    committeeReviewZeroQuestionBillCount: 0,
    committeeReviewPointCount: 0,
    committeeReviewMissingPointCount: 0,
    committeeReviewNoRontenBillCount: 0,
    committeeReviewAfterVoteBills: ["議第39号"],
  };
  const doc = (entrances: AiReadersSessionEntrance[]) =>
    buildAiReadersDocument({
      sessionNames: [],
      lastUpdated: null,
      committeeReviewCount: 65,
      webUrl: PROD_URL,
      sessionEntrances: entrances,
    });
  const reading = (entrances: AiReadersSessionEntrance[]) =>
    doc(entrances).sections.find((s) => s.heading === "委員会の審査の読み方")
      ?.lines ?? [];

  it("討議をするかを起立で決めた議案がある会期だけ、委員会の審査の行の下に1行（指示書の字のまま）", () => {
    expect(proposalLine(r509)).toBe(
      "　　委員間討議の申出があり、討議をするかどうかを起立で決めた議案：3（討議をした1、しなかった2）"
    );
    const md = toAiReadersMarkdown(doc([r603, r509]));
    const lines = md.split("\n");
    const i = lines.findIndex((x) => x.startsWith("　委員会の審査（議案25件"));
    // 委員会の審査の行、集計の1行、討議をするかの1行の順
    expect(lines[i + 2]).toBe(proposalLine(r509));
    expect(md.split("討議をするかどうかを起立で決めた議案：")).toHaveLength(2);
  });

  it("読み方の節に、委員間討議の委員長の言葉の行のすぐあとに1行。持つ会期が無ければ何も足さない", () => {
    const withProposal = reading([r603, r509]);
    const i = withProposal.indexOf(PROPOSAL_READING_LINE);
    expect(i).toBeGreaterThan(0);
    expect(withProposal[i - 1]).toBe(
      "・委員間討議の所に「委員長：」とあるのも、討議の途中や終わりに、委員長が言った言葉です。記録の文字のままです。"
    );
    expect(PROPOSAL_READING_LINE).toBe(
      "・委員間討議の申出があり、討議をするかどうかを起立で決めた議案（会期ごとの入口に数があります）は、委員間討議の所のすぐ上に「委員間討議の申出」として、申出から決まるまでのやり取りを記録の順に並べています。委員の発言は要約で、委員長の言葉と起立の結果は記録の字のままです。"
    );
    const without = { ...r509, committeeReviewProposal: null };
    expect(proposalLine(without)).toBeNull();
    expect(reading([r603, without])).not.toContain(PROPOSAL_READING_LINE);
    expect(toAiReadersMarkdown(doc([r603, without]))).not.toContain(
      "起立で決めた"
    );
  });

  it("採決のあとの協議の行は、一覧の行から議案を並べる（新しい会期から）。附帯決議の字を使わない", () => {
    const line = afterVoteReadingLine([r603, r509]);
    expect(line).toBe(
      "・採決のあとに、委員会が決議や、委員会としての要望・意見の扱いを協議した記録がある議案は、その協議の発言の要約と、決まったことの言葉を、委員会の審査の欄に載せています（いまは、令和6年3月の議第39号、令和5年9月の議第103号）。委員長が同じ日に理事者に述べた言葉や、翌日の委員会のはじめの言葉があるときは、それも記録の字のまま載せています。"
    );
    expect(line).not.toContain("附帯決議");
    const lines = reading([r603, r509]);
    // 閉会中の継続審査の行のあと、委員間討議の発言の要約の行の前
    const i = lines.indexOf(line as string);
    expect(lines[i - 1]).toMatch(/^・閉会中の継続審査になった議案は/);
    expect(lines[i + 1]).toMatch(/^・委員間討議は、委員の発言の要約です。/);
    // 議第39号だけの会期の並び（9月の委員会の審査が入る前）
    expect(afterVoteReadingLine([r603])).toContain(
      "（いまは、令和6年3月の議第39号）。"
    );
    // そういう議案が無ければ行を出さない
    expect(
      afterVoteReadingLine([{ ...r603, committeeReviewAfterVoteBills: [] }])
    ).toBeNull();
  });
});

describe("請願の審査の1行と読み方（2026-12-18、令和5年 第11段階）", () => {
  const r506: AiReadersSessionEntrance = {
    name: "令和5年第3回定例会（6月定例会）",
    slug: "reiwa5-06-teireikai",
    billCount: 30,
    questionerCount: 16,
    committeeReviewBillCount: 9,
    committeeReviewExchangeCount: 87,
    committeeReviewZeroQuestionBillCount: 1,
    committeeReviewPointCount: 0,
    committeeReviewMissingPointCount: 0,
    committeeReviewNoRontenBillCount: 0,
    committeeReviewPetition: {
      reviewCount: 1,
      hearingExchangeCount: 15,
      questionCount: 12,
    },
  };
  const plain: AiReadersSessionEntrance = {
    ...r506,
    slug: "reiwa5-09-teireikai",
    committeeReviewPetition: null,
  };
  const doc = (entrances: AiReadersSessionEntrance[]) =>
    buildAiReadersDocument({
      sessionNames: [],
      lastUpdated: null,
      committeeReviewCount: 9,
      webUrl: PROD_URL,
      sessionEntrances: entrances,
    });

  it("請願の審査がある会期だけ1行（指示書の字のまま）。読み方の節にも1つ", () => {
    expect(petitionLine(r506)).toBe(
      "　　請願の審査：1（参考人招致のやり取り 15、紹介議員への質疑 12問）"
    );
    const md = toAiReadersMarkdown(doc([plain, r506]));
    expect(md.split("請願の審査：")).toHaveLength(2);
    expect(md).toContain(PETITION_READING_LINE);
  });

  it("請願の審査が無い会期には何も足さない（0とも出さない）", () => {
    expect(petitionLine(plain)).toBeNull();
    expect(petitionLine({})).toBeNull();
    const md = toAiReadersMarkdown(doc([plain]));
    expect(md).not.toContain("請願の審査");
  });
});

describe("議員ごとの入口（2026-12-19、議員 第1段階）", () => {
  const base = {
    sessionNames: ["会期A"],
    lastUpdated: { year: 2026, month: 12, day: 19 },
    committeeReviewCount: 0,
    webUrl: `${PROD_URL}/`,
    sessionEntrances: [],
  };
  const members = [
    {
      seat: 1,
      name: "丸山純平",
      resignedOn: null,
      questionCount: 14,
      reviewBillCount: 47,
    },
    {
      seat: 2,
      name: "中村匠郎",
      resignedOn: null,
      questionCount: 9,
      reviewBillCount: 29,
    },
  ];

  it("議席番号の順に、氏名・数・読める形の URL を行の終わりに", () => {
    const doc = buildAiReadersDocument({ ...base, memberEntrances: members });
    const s = doc.sections.find((x) => x.heading === MEMBER_ENTRANCES_HEADING);
    expect(s?.lines).toEqual([
      `議員ごとのページの URL です。議席番号の順に並べています。議員の一覧は ${PROD_URL}/members にあります。`,
      `・1番 丸山純平（一般質問 14回、委員会で問いをした議案 47件）：${PROD_URL}/members/丸山純平`,
      `・2番 中村匠郎（一般質問 9回、委員会で問いをした議案 29件）：${PROD_URL}/members/中村匠郎`,
    ]);
    // ページでは URL の所だけがリンクになる
    expect(splitLineByUrl(s?.lines[1] ?? "").filter((p) => p.isUrl)).toEqual([
      { text: `${PROD_URL}/members/丸山純平`, isUrl: true },
    ]);
    const reading = doc.sections.find(
      (x) => x.heading === "書いてあることの読み方"
    );
    expect(reading?.lines.slice(-4)).toEqual([...MEMBER_READING_LINES]);
  });

  it("辞職した議員の行は、かっこの頭に辞職の日（議員 第3段階）", () => {
    const doc = buildAiReadersDocument({
      ...base,
      memberEntrances: [
        {
          seat: 4,
          name: "益田大輔",
          resignedOn: "2026-08-17",
          questionCount: 13,
          reviewBillCount: 138,
        },
      ],
    });
    const s = doc.sections.find((x) => x.heading === MEMBER_ENTRANCES_HEADING);
    expect(s?.lines[1]).toBe(
      `・4番 益田大輔（令和8年8月17日 辞職。一般質問 13回、委員会で問いをした議案 138件）：${PROD_URL}/members/益田大輔`
    );
  });

  it("議員が無ければ、節も読み方の3文も出さない（前と同じ）", () => {
    const doc = buildAiReadersDocument(base);
    expect(
      doc.sections.some((x) => x.heading === MEMBER_ENTRANCES_HEADING)
    ).toBe(false);
    const reading = doc.sections.find(
      (x) => x.heading === "書いてあることの読み方"
    );
    expect(reading?.lines.some((l) => l.includes("議員のページ"))).toBe(false);
  });
});

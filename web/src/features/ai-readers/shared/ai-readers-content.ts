/**
 * 高山市版: 「AI で読む方へ」の文言。ページ（/for-ai-readers）と /llms.txt の両方がここから出る。
 * 文言はここだけで持つ。変えるときは、ページと llms.txt が同じ中身になっているか確かめること。
 * 会期名・最終更新日・委員会の審査がある議案の数・会期ごとの入口の件数は DB から差し込む（load-ai-readers-data.ts）。
 */
import { siteConfig } from "@/config/site.config";
import { resignedLabel } from "@/features/members/shared/members";

/** 会期ごとの入口の1かたまり（数は会期ごとのページと同じ数え方） */
export type AiReadersSessionEntrance = {
  name: string;
  slug: string;
  /** 会期ごとの議案の一覧のページの「○件」 */
  billCount: number;
  /** 一般質問をした議員の数 */
  questionerCount: number;
  /** 会期ごとの委員会の審査の一覧のページの「○件・○問」を、委員会をまたいで足したもの */
  committeeReviewBillCount: number;
  committeeReviewExchangeCount: number;
  /**
   * 会期ごとの集計（2026-12-16、令和6年 第3段階）。数は会期ごとの委員会の審査の一覧のページの行から数える
   * （totalCommitteeReviewCounts）：質疑が0問の議案の数、論点整理で出た論点の数と、そのうち質疑が記録に
   * 見当たらないものの数、論点整理の記録が無い委員会の議案の数
   */
  committeeReviewZeroQuestionBillCount: number;
  committeeReviewPointCount: number;
  committeeReviewMissingPointCount: number;
  committeeReviewNoRontenBillCount: number;
  /**
   * どの議案についての問いかの札がある一括審査の数（2026-12-18、令和5年 第3段階。aboutBillsSessionCounts）。
   * 札がある一括審査が無い会期は null か項目なし（行を出さない。0とも出さない）
   */
  committeeReviewAboutBills?: {
    groupCount: number;
    billCount: number;
    unnamedBillCount: number;
  } | null;
  /**
   * 討議をするかを起立で決めた議案の数（2026-12-18、令和5年 第7段階。proposalSessionCounts）。
   * そういう議案が無い会期は null か項目なし（行を出さない。0とも出さない）
   */
  committeeReviewProposal?: {
    billCount: number;
    heldCount: number;
    notHeldCount: number;
  } | null;
  /** 採決のあとの協議がある議案の番号（2026-12-18。afterVoteBillNumbers）。無い会期は空か項目なし */
  committeeReviewAfterVoteBills?: string[];
  /**
   * 請願の審査の数（2026-12-18、令和5年 第11段階。petitionSessionCounts）。請願の審査が無い会期は null か項目なし
   * （行を出さない。0とも出さない）
   */
  committeeReviewPetition?: {
    reviewCount: number;
    hearingExchangeCount: number;
    questionCount: number;
  } | null;
};

export type AiReadersDynamic = {
  /** 入っている会期の名前（並べる順のまま出す） */
  sessionNames: string[];
  /** 最終更新日（日本時間）。データが無いときは null */
  lastUpdated: { year: number; month: number; day: number } | null;
  /** 委員会の審査がある議案の数（bill_committee_reviews の行の数）。0なら「委員会の審査の読み方」を出さない */
  committeeReviewCount: number;
  /** サイトの URL（env.webUrl） */
  webUrl: string;
  /** 会期ごとの入口（開始日の新しい順） */
  sessionEntrances: AiReadersSessionEntrance[];
  /** 議員ごとの入口（議席番号の順。2026-12-19、議員 第1段階）。無ければ節を出さない */
  memberEntrances?: AiReadersMemberEntrance[];
};

/** 議員ごとの入口の1行（数は議員の一覧のページと同じ数え方） */
export type AiReadersMemberEntrance = {
  seat: number;
  name: string;
  /** 辞職の日（辞職した議員だけ。ほかは null） */
  resignedOn: string | null;
  questionCount: number;
  reviewBillCount: number;
};

export const MEMBER_ENTRANCES_HEADING = "議員ごとの入口";

/**
 * 「議員ごとの入口」（2026-12-19、議員 第1段階）。24人を議席番号の順に、氏名・URL・数。
 * URL は氏名の字のまま（読める形）。行の終わりに置く（ページで URL をリンクにするとき、URL のあとに字が続かないように）
 */
function memberEntranceSections(
  entrances: AiReadersMemberEntrance[] | undefined,
  webUrl: string
): AiReadersSection[] {
  if (!entrances || entrances.length === 0) return [];
  const url = webUrl.replace(/\/+$/, "");
  return [
    {
      heading: MEMBER_ENTRANCES_HEADING,
      lines: [
        `議員ごとのページの URL です。議席番号の順に並べています。議員の一覧は ${url}/members にあります。`,
        ...entrances.map(
          (e) =>
            `・${e.seat}番 ${e.name}（${e.resignedOn ? `${resignedLabel(e.resignedOn)}。` : ""}一般質問 ${e.questionCount}回、委員会で問いをした議案 ${e.reviewBillCount}件）：${url}/members/${e.name}`
        ),
      ],
    },
  ];
}

/** 「書いてあることの読み方」の、議員のページの説明（議員ごとの入口があるときだけ出す。3文） */
export const MEMBER_READING_LINES = [
  "・議員のページには、その議員の議席番号、いまの会派（市の会派別名簿による。名簿の日付つき）と一般質問の通告のときの会派、議長・副議長だった期間、常任委員会の所属と、一般質問の大項目、委員会で問いをした議案と問いの数が並んでいます。URL は、/members/ のあとに氏名の字を付けたものです。",
  "・委員会の問いの数は、記録の発言をこのサイトがやり取りに分けて数えたもので、一括して審査された議案の問いは、まとまりで1回と数えています。",
  "・本会議での質疑・討論は、議員のページに入っていません。それぞれの議案のページにあります。",
  "・議員のページの一般質問は、大項目の題だけです。問いと答弁の要約は、それぞれの一般質問のページにあります。",
] as const;

export type AiReadersSection = {
  heading: string;
  lines: string[];
};

export type AiReadersDocument = {
  title: string;
  intro: string;
  sections: AiReadersSection[];
};

export const AI_READERS_TITLE = "AI で読む方へ";

/** 入っている会期の一覧。1行に1つの会期を、字下げした「・」で並べる（2026-12-13、令和7年がそろったので1文から箇条書きに） */
function sessionNameLines(names: string[]): string[] {
  return names.length > 0
    ? names.map((name) => `　・${name}`)
    : ["　（まだ会期がありません）"];
}

function formatLastUpdated(date: AiReadersDynamic["lastUpdated"]): string {
  return date ? `${date.year}年${date.month}月${date.day}日` : "（不明）";
}

export const SESSION_ENTRANCES_HEADING = "会期ごとの入口";

/**
 * 「会期ごとの入口」（2026-12-16）。AI が説明のページで止まらず会期のページへ進めるよう、URL を並べる。
 * 会期に無いもの（数が0）の行は出さない。行頭の「・」と全角の空白は文字のまま
 */
function sessionEntranceSections(
  entrances: AiReadersSessionEntrance[],
  webUrl: string
): AiReadersSection[] {
  if (entrances.length === 0) return [];
  const url = webUrl.replace(/\/+$/, "");
  const lines = [
    "会期ごとのページの URL です。知りたい会期のページを開くと、そこから議案や質問の1件ずつのページへ進めます。",
    "委員会の審査の一覧には、議案ごとに、論点の数、質疑の数、尋ねた委員、委員間討議があったかが並んでいます。",
  ];
  for (const e of entrances) {
    const base = `${url}/sessions/${e.slug}`;
    lines.push(`・${e.name}`);
    if (e.billCount > 0) {
      lines.push(`　議案（${e.billCount}件）：${base}/bills`);
    }
    if (e.questionerCount > 0) {
      lines.push(`　一般質問（${e.questionerCount}人）：${base}/questions`);
    }
    if (e.committeeReviewBillCount > 0) {
      lines.push(
        `　委員会の審査（議案${e.committeeReviewBillCount}件・質疑${e.committeeReviewExchangeCount}問）：${base}/committee-reviews`
      );
      const counts = committeeReviewCountsLine(e);
      if (counts) lines.push(counts);
      const about = aboutBillsLine(e);
      if (about) lines.push(about);
      const proposal = proposalLine(e);
      if (proposal) lines.push(proposal);
      const petition = petitionLine(e);
      if (petition) lines.push(petition);
    }
  }
  lines.push(
    // 市長の答弁（2026-12-29）。会期ごとの数と、入っていないものは、そのページに書いてある（ここには数を持たない）
    `市長が一般質問と委員会で答えた答弁の要約を、会期ごとに並べたページ：${url}/mayor`,
    `すべてのページの URL は、サイトマップ（${url}/sitemap.xml）にあります。`,
    "検索は、/search?q= のあとに言葉を付けた URL で引けます。言葉を空白で区切ると、全部の言葉が入ったものを探します。出るのは、議案と一般質問のそれぞれ50件までで、それより多く当たったときは、当たった件数も書いています。もれなく調べるときは、会期ごとのページから見てください。"
  );
  return [{ heading: SESSION_ENTRANCES_HEADING, lines }];
}

/**
 * 会期ごとの入口の、委員会の審査の行の下の1行（2026-12-16）。数が0の項目は出さない
 * （質疑が0問の議案が無い会期は1文目を、論点が無い会期は2文目を出さない。どちらも無ければ行ごと出さない）。
 * 論点整理の記録が無い委員会の議案がある会期だけ、論点の数に入れていないことを添える
 */
export function committeeReviewCountsLine(
  e: Pick<
    AiReadersSessionEntrance,
    | "committeeReviewZeroQuestionBillCount"
    | "committeeReviewPointCount"
    | "committeeReviewMissingPointCount"
    | "committeeReviewNoRontenBillCount"
  >
): string | null {
  const parts: string[] = [];
  if (e.committeeReviewZeroQuestionBillCount > 0) {
    parts.push(
      `うち質疑が0問の議案は${e.committeeReviewZeroQuestionBillCount}件（説明と採決は行われています）。`
    );
  }
  if (e.committeeReviewPointCount > 0) {
    parts.push(
      `論点整理で出た論点${e.committeeReviewPointCount}のうち、質疑が記録に見当たらないものは${e.committeeReviewMissingPointCount}` +
        (e.committeeReviewNoRontenBillCount > 0
          ? "（論点整理の記録が無い委員会の議案は、論点の数に入れていません）。"
          : "。")
    );
  }
  return parts.length > 0 ? `　　${parts.join("")}` : null;
}

/**
 * 会期ごとの入口の、どの議案についての問いかの札の1行（2026-12-18、令和5年 第3段階）。
 * 札がある一括審査がある会期だけ（無い会期は null。0とも出さない）
 */
export function aboutBillsLine(
  e: Pick<AiReadersSessionEntrance, "committeeReviewAboutBills">
): string | null {
  const a = e.committeeReviewAboutBills;
  if (!a || a.groupCount <= 0) return null;
  return `　　一括審査のうち、問いごとに議案の札を付けたもの：${a.groupCount}まとまり（${a.billCount}議案）。そのうち、名指しの問いが記録に見当たらない議案：${a.unnamedBillCount}。`;
}

/**
 * 会期ごとの入口の、討議をするかを起立で決めた議案の1行（2026-12-18、令和5年 第7段階）。文言は指示書のとおり。
 * そういう議案がある会期だけ（無い会期は null。0とも出さない）。数は会期ごとの委員会の審査の一覧の行から数える
 */
export function proposalLine(
  e: Pick<AiReadersSessionEntrance, "committeeReviewProposal">
): string | null {
  const p = e.committeeReviewProposal;
  if (!p || p.billCount <= 0) return null;
  return `　　委員間討議の申出があり、討議をするかどうかを起立で決めた議案：${p.billCount}（討議をした${p.heldCount}、しなかった${p.notHeldCount}）`;
}

/**
 * 会期ごとの入口の、請願の審査の1行（2026-12-18、令和5年 第11段階）。文言は指示書のとおり。
 * 請願の審査がある会期だけ（無い会期は null。0とも出さない）。数は会期ごとの委員会の審査の一覧の行から数える
 */
export function petitionLine(
  e: Pick<AiReadersSessionEntrance, "committeeReviewPetition">
): string | null {
  const p = e.committeeReviewPetition;
  if (!p || p.reviewCount <= 0) return null;
  return `　　請願の審査：${p.reviewCount}（参考人招致のやり取り ${p.hearingExchangeCount}、紹介議員への質疑 ${p.questionCount}問）`;
}

/** 「委員会の審査の読み方」の、請願の審査の説明（請願の審査がある会期があるときだけ出す。3文） */
export const PETITION_READING_LINE =
  "・請願の審査（会期ごとの入口に数があります）では、問いに答えるのは理事者でなく、紹介議員（委員会の委員）と、参考人として招かれた請願者です。請願者の説明と答えは要約で、請願者の氏名は載せていません。委員会の採決は「採択に賛成の起立」、本会議の採決は「委員長報告に賛成の起立」を求めるもので、向きが違うことがあるので、どちらも記録の字のまま載せています。";

/** 「委員会の審査の読み方」の、討議をするかを起立で決めた所の説明（そういう議案がある会期があるときだけ出す） */
export const PROPOSAL_READING_LINE =
  "・委員間討議の申出があり、討議をするかどうかを起立で決めた議案（会期ごとの入口に数があります）は、委員間討議の所のすぐ上に「委員間討議の申出」として、申出から決まるまでのやり取りを記録の順に並べています。委員の発言は要約で、委員長の言葉と起立の結果は記録の字のままです。";

/** "reiwa6-03-teireikai" → "令和6年3月"（形が違う slug は null） */
function sessionMonthOf(slug: string): string | null {
  const m = /^reiwa(\d+)-(\d{2})-/.exec(slug);
  return m ? `令和${Number(m[1])}年${Number(m[2])}月` : null;
}

/**
 * 「委員会の審査の読み方」の、採決のあとの協議の行（2026-12-17。2026-12-18 に2件に合う言い方にした）。
 * かっこの中の議案は、会期ごとの入口の数と同じ一覧の行から並べる（新しい会期から。会期の中は議案番号の順）。
 * そういう議案が無ければ null（行を出さない）
 */
export function afterVoteReadingLine(
  entrances: Pick<
    AiReadersSessionEntrance,
    "name" | "slug" | "committeeReviewAfterVoteBills"
  >[]
): string | null {
  const named = entrances.flatMap((e) => {
    const bills = e.committeeReviewAfterVoteBills ?? [];
    return bills.length > 0
      ? [`${sessionMonthOf(e.slug) ?? e.name}の${bills.join("・")}`]
      : [];
  });
  if (named.length === 0) return null;
  return (
    "・採決のあとに、委員会が決議や、委員会としての要望・意見の扱いを協議した記録がある議案は、その協議の発言の要約と、決まったことの言葉を、委員会の審査の欄に載せています" +
    `（いまは、${named.join("、")}）。` +
    "委員長が同じ日に理事者に述べた言葉や、翌日の委員会のはじめの言葉があるときは、それも記録の字のまま載せています。"
  );
}

/** 「委員会の審査の読み方」の、どの議案についての問いかの札の説明（札がある会期があるときだけ出す） */
export const ABOUT_BILLS_READING_LINE =
  "・一括して審査された議案の一部（会期ごとの入口に数があります）は、問いごとに「どの議案についての問いか」の札を付けています。札を付けたのはこのサイトで、よりどころは記録の字（問いか答弁に出る議案番号か施設の名前）です。札の無い問いが、その議案に関わらないという意味ではありません。";

/** 「委員会の審査の読み方」。委員会の審査がある議案が0件なら節ごと出さない */
function committeeReviewSections(
  count: number,
  totalBillCount: number,
  hasAboutBills = false,
  hasProposal = false,
  afterVoteLine: string | null = null,
  hasPetition = false
): AiReadersSection[] {
  if (count <= 0) return [];
  return [
    {
      heading: "委員会の審査の読み方",
      lines: [
        `・議案のページの「委員会の審査」は、高山市議会の委員会記録をもとにしています。この欄がある議案は、入っている議案${totalBillCount}件のうち、いまは${count}件です。`,
        "・この欄が無い議案は、まだ入れていないだけです。委員会の審査が無かったという意味ではありません。",
        "・論点は、委員会が審査の前に行う論点整理での委員長のまとめから、このサイトが切り出したものです。言葉は委員長の言葉のままで、まとめの全文も載せています。問いと答弁は要約です。委員は氏名を、答弁した人は役職だけを書いています。",
        "・どの問いをどの論点に当てたかは、このサイトの読み方です。論点を直接尋ねた問いだけを数えています。",
        "・「質疑は記録に見当たらない」は、その論点を直接尋ねた問いが記録に無いということです。審査をしていないという意味ではありません。休憩中の協議は記録に残らず、議案になる前に別の日の委員会で協議されていることもあります。",
        "・質疑が「0問」の議案は、審査の回の記録に、委員の質疑が無かった議案です。理事者の説明と採決は行われています。",
        "・予算決算特別委員会と、自治基本条例等及び総合計画に関する特別委員会は、論点整理の回の記録が見当たらないので、論点は載せていません。質疑を記録の順に並べています。",
        "・質疑の所に「委員長（問いの前に）」「委員長（問いの途中で）」とあるのは、質疑の途中で、委員長が委員に言った言葉です。記録の文字のままです。",
        "・委員間討議の所に「委員長：」とあるのも、討議の途中や終わりに、委員長が言った言葉です。記録の文字のままです。",
        // 討議をするかを起立で決めた議案がある会期があるときだけ（2026-12-18）。無ければ前のまま
        ...(hasProposal ? [PROPOSAL_READING_LINE] : []),
        "・予算決算特別委員会の当初予算（令和8年3月の議第28号、令和7年3月の議第40号）は、委員長が審査の初めに述べた方法のとおり、款ごとに区切って質疑が行われました。区切りの名前は委員長の言葉のままで、区切りごとに、質疑を記録の順に並べています。",
        "・区切りの表の「説明した人」は、その区切りの初めに説明した理事者の役職です。説明の中身は要約していません。",
        "・答弁を待たせて、あとで答えたときは、記録の順のまま、答えが出た所のやり取りに置いています。そのため、問いとは別の話の答弁が並ぶことがあります。どの問いへの答えかは、その答弁の初めに書いています。前の答弁を、あとで訂正・補足したときも同じです。",
        "・「委員長（答弁のあとに）」とあるのは、答弁のあとで、委員長が質疑の範囲について言った言葉です。記録の文字のままです。",
        "・「委員長（答弁の前に）」「委員長（答弁の途中で）」は、問いのあとや、2つの答弁のあいだに委員長が述べた言葉です。記録の文字のまま載せています。",
        "・採決のあとに理事者が発言したときは、結果の下に「採決のあとの発言」として載せています。",
        "・「はい・いいえでは答えていない」は、はい・いいえを求めた問いに、答弁がその言葉では答えていないということです。問いと答弁の言葉を並べてあります。",
        "・記録で伏せ字になっている所は、そう書いています。中身は書いていません。",
        "・上のメニューの「委員会」は、この欄がある議案の一覧です。質疑の数は、委員の問いと、それへの答弁の組を1問と数えています。",
        "・一括して審査された議案は、同じ論点と質疑を、それぞれの議案のページに出しています。質疑の数（○問）は、まとまりで1回だけ数えています。議案の数（○件）は1件ずつ数えています。",
        // どの議案についての問いかの札がある会期があるときだけ（2026-12-18）。無ければ前のまま
        ...(hasAboutBills ? [ABOUT_BILLS_READING_LINE] : []),
        "・一括して審査された議案で、論点整理が議案によって別の日に行われたときは、委員長のまとめを日ごとに載せ、論点の表に、どの日の論点かを書いています。",
        "・2つの委員会の連合審査会で説明と質疑が行われた議案（令和6年12月の議第100号）は、連合審査会の質疑を、付託された委員会の審査の欄に載せ、問いをした委員の名前のそばに、その委員の委員会を書いています。付託された委員会では質疑は無く、委員間討議と採決が行われました。論点は、2つの委員会の論点整理から、委員会ごとに分けて載せています。",
        "・継続審査とするかの採決が行われた議案は、その採決の結果を「継続審査とするかの採決」として、議案の結果とは分けて載せています。",
        "・閉会中の継続審査になった議案は、上程された会期に載せています（委員会の審査の日と本会議の採決の日が、次の会期のものでも）。",
        // 採決のあとの協議がある議案があるときだけ。かっこの中の議案は一覧の行から並べる（2026-12-18）
        ...(afterVoteLine ? [afterVoteLine] : []),
        // 請願の審査がある会期があるときだけ（2026-12-18、令和5年 第11段階）。無ければ前のまま
        ...(hasPetition ? [PETITION_READING_LINE] : []),
        "・委員間討議は、委員の発言の要約です。発言した委員が言ったことだけを書いています。賛成、反対は、委員が自分でそう言ったときだけ書いています。",
        "・審査のあと、別の日の委員会で答弁が訂正されたときは、もとのやり取りに、その日の答弁として足し、上に「○年○月○日の委員会での答弁」と書いています。もとの答弁の要約は、訂正の前の記録のままです。",
      ],
    },
  ];
}

/** 入っている議案の数（会期ごとの議案の一覧のページの「○件」の和） */
function totalBillCount(entrances: AiReadersSessionEntrance[]): number {
  return entrances.reduce((n, e) => n + e.billCount, 0);
}

export function buildAiReadersDocument(
  dynamic: AiReadersDynamic
): AiReadersDocument {
  return {
    title: AI_READERS_TITLE,
    intro:
      "このページは、このサイトを読む AI と、AI を使って読む人のための説明です。",
    sections: [
      {
        heading: "このサイトについて",
        lines: [
          "・高山市や高山市議会の公式サイトではありません。政党が運営するものでもありません。個人が、市議会の公表資料をもとに作ったまとめです。",
          `・高山市議会の公式サイトは、このサイトとは別にあります：${siteConfig.councilBaseUrl}`,
          `・入っているのは、次の会期です。最終更新は${formatLastUpdated(dynamic.lastUpdated)}です。`,
          ...sessionNameLines(dynamic.sessionNames),
          "・答弁と委員会の質疑の要約は AI が作り、載せる前に、別の AI が会議録や委員会記録と並べてすべて読んで直しています。数字は機械で照らしています。運営者がすべてを原本と照らしたわけではありません。",
        ],
      },
      ...sessionEntranceSections(dynamic.sessionEntrances, dynamic.webUrl),
      ...memberEntranceSections(dynamic.memberEntrances, dynamic.webUrl),
      {
        heading: "書いてあることの読み方",
        lines: [
          "・議案の「やさしい版」は、内容を言い換えた説明です。「くわしい版」の数字と固有名詞は、もとの資料の文字のままです。",
          "・一般質問の項目は、議会が公表した通告の文言のままです。",
          "・答弁は、会議録をもとにした要約です。答弁した人が述べたことだけを書いています。正確な発言は、高山市議会の会議録で確かめてください。",
          "・要約にある「今月」「本年」「昨年」「今年度」「来年度」は、質問や審査のあった日を基準にした言葉です。",
          "・状態の札の「可決」には認定・同意・承認を、「否決」には不採択を含みます。正確な言葉は、札のすぐ下の1行（上程・付託・結果）にあります。",
          "・議案番号は、年ごとに1から振り直されます。番号は、会期と組にして読んでください。",
          ...(dynamic.memberEntrances && dynamic.memberEntrances.length > 0
            ? MEMBER_READING_LINES
            : []),
        ],
      },
      ...committeeReviewSections(
        dynamic.committeeReviewCount,
        totalBillCount(dynamic.sessionEntrances),
        dynamic.sessionEntrances.some((e) => aboutBillsLine(e) !== null),
        dynamic.sessionEntrances.some((e) => proposalLine(e) !== null),
        afterVoteReadingLine(dynamic.sessionEntrances),
        dynamic.sessionEntrances.some((e) => petitionLine(e) !== null)
      ),
      {
        heading: "令和7年以前の会期について",
        lines: [
          "・令和7年以前の会期は、いまの議員の任期（令和5年5月から）の分を入れています。入っている会期は、上の一覧のとおりです。",
          "・令和7年以前の予算と決算の議案は、市の「提出議案の概要」「当初予算の概要」と会議録から作っています。予算書・補正予算書・決算書の細目（事業ごとの金額、継続費、債務負担行為、地方債など）は入れていません。",
          "・条例などの議案は、議案書と概要、会議録から作っています。",
          "・会派と議員は、その会期の時点のものです。会期によって違うことがあります。",
        ],
      },
      {
        heading: "入っていないもの",
        lines: [
          "・答弁した職員の氏名、請願者の名前は入れていません。",
          "・議案書、会議録、委員会記録に書かれていない理由や経過は、このサイトにもありません。",
        ],
      },
      {
        heading: "人に伝えるとき",
        lines: [
          "・内容を引用するときは、各ページの「出典」にある市の資料（提出議案の資料、一般質問通告書、会議録、委員会記録）を示してください。",
          "・このサイトの要約と市の資料が食い違うときは、市の資料が正しいものとして扱ってください。",
        ],
      },
    ],
  };
}

/** 行の中の URL（http(s):// から、空白か全角の括弧閉じの前まで）。ページではこの所をリンクにする */
export const URL_IN_LINE = /(https?:\/\/[^\s）]+)/;

/** 行を、文字と URL に分ける（ページでリンクにするため） */
export function splitLineByUrl(
  line: string
): { text: string; isUrl: boolean }[] {
  return line
    .split(new RegExp(URL_IN_LINE.source, "g"))
    .filter((part) => part !== "")
    .map((part) => ({ text: part, isUrl: URL_IN_LINE.test(part) }));
}

/** /llms.txt 用。見出しに # を付け、行はそのまま（行頭の「・」も変えない） */
export function toAiReadersMarkdown(doc: AiReadersDocument): string {
  const parts = [`# ${doc.title}`, doc.intro];
  for (const section of doc.sections) {
    parts.push(`## ${section.heading}`, section.lines.join("\n"));
  }
  return `${parts.join("\n\n")}\n`;
}

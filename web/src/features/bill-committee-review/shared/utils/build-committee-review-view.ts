import {
  type CommitteeAboutBills,
  type CommitteeAnswer,
  type CommitteeExchangeGroup,
  type CommitteeExchangeView,
  type CommitteePartRow,
  type CommitteePetition,
  type CommitteePetitionUnanswered,
  type CommitteePetitionView,
  type CommitteePointGroup,
  type CommitteePointRow,
  type CommitteeReviewRecord,
  type CommitteeReviewView,
  type CommitteeRontenRound,
  INTRODUCER_ROLE,
  PETITIONER_ROLE,
} from "../types";

/** 欄の注記（4文）。文言は指示書のとおり */
export const COMMITTEE_REVIEW_NOTES = [
  "問いと答弁は、委員会記録をもとにした要約です。",
  "論点は、論点整理での委員長のまとめから、このサイトが切り出したものです。",
  "どの問いをどの論点に当てたかは、このサイトの読み方です。",
  "「質疑は記録に見当たらない」は、その論点を直接尋ねた問いが記録に無いということで、審査をしていないという意味ではありません。",
] as const;

/** 論点整理の回が無い委員会（予算決算特別委員会）の注記（2文）。文言は指示書のとおり */
export const NO_RONTEN_NOTE =
  "この委員会は、論点整理の回の記録が見当たらないので、論点は載せていません。質疑を記録の順に並べています。";
export const COMMITTEE_REVIEW_NOTES_NO_RONTEN = [
  COMMITTEE_REVIEW_NOTES[0],
  NO_RONTEN_NOTE,
] as const;

/** 区切りを持つ議案（3月の議第28号）の注記の3文目。文言は指示書のとおり */
export const PARTS_NOTE =
  "この議案は、委員長が述べた審査の方法のとおり、款ごとに区切って質疑が行われました。区切りの名前は委員長の言葉のままです。";
export const COMMITTEE_REVIEW_NOTES_PARTS = [
  ...COMMITTEE_REVIEW_NOTES_NO_RONTEN,
  PARTS_NOTE,
] as const;

/** 区切りの表の下の1行 */
export const PARTS_EXPLANATION_NOTE = "理事者の説明は要約していません。";

/** 区切りの表で、説明が無い区切り（区切り9）の「説明した人」 */
export const NO_EXPLAINER = "説明なし";

/** 区切りの見出しの id（表の区切りの名前から飛ぶ先） */
export function committeePartAnchorId(no: number): string {
  return `committee-review-part-${no}`;
}

const CIRCLED = "①②③④⑤⑥⑦⑧⑨⑩⑪⑫⑬⑭⑮⑯⑰⑱⑲⑳";

/** 質疑が0問の議案の、質疑の所の1行目。文言は指示書のとおり */
export const NO_QUESTION_NOTE = "委員の質疑は、記録にありません。";

/** 論点整理の回があって、本会議の質疑についての言葉が記録に無い議案（令和7年3月の議第12号）の行。文言は指示書のとおり */
export const NO_HONKAIGI_SHITSUGI_LINE =
  "本会議の質疑：論点整理の回の記録に、本会議の質疑についての言葉はありません。";

/** 採決のあとの理事者の発言の塊の見出しと注記。文言は指示書のとおり */
export const AFTER_HEADING = "採決のあとの発言";
export const AFTER_NOTE =
  "議案の審査を終えたあとの発言です。採決には関わりません。";

/** 区切りの表で、質疑が無い区切りの「尋ねた委員」 */
export const NO_QUESTIONER = "―";

/** 委員長のまとめの見出し */
export const RONTEN_SOURCES_HEADING = "論点整理での委員長のまとめ";

/** 論点の表の「論点整理の回」の列の見出し（論点整理の回が2つある一括審査だけ） */
export const POINT_ROUND_HEADING = "論点整理の回";

/**
 * 論点整理の回の名前：「令和7年6月5日（議第63号）」「令和7年6月13日（議第68号・議第69号）」。
 * 別の委員会の論点整理の回がある議案（令和6年12月の議第100号）は、議案の代わりに委員会：「令和6年12月5日（総務環境委員会）」
 */
export function rontenRoundLabel(rd: CommitteeRontenRound): string {
  return `${formatReiwaDate(rd.date)}（${rd.committee ?? rd.bills.join("・")}）`;
}

/** 回ごとの本会議の質疑の行の、回の呼び方：「産業建設委員会の論点整理」「令和6年12月11日の論点整理」 */
function rontenRoundName(rd: CommitteeRontenRound): string {
  return `${rd.committee ?? formatReiwaDate(rd.date)}の論点整理`;
}

/** 論点の表の、委員会ごとのまとまりの見出し（議第100号）：「産業建設委員会の論点整理から」 */
export function pointGroupHeading(committee: string): string {
  return `${committee}の論点整理から`;
}

/** 採決のあとの委員長の言葉の、要点の行の見出し */
export const CHAIR_AFTER_HEADING = "採決のあとの委員長の言葉";

/** 採決のあとの協議（令和6年3月の議第39号）の札と、決まったことの見出し */
export const AFTER_VOTE_BADGE = "採決のあとの協議";
export const AFTER_VOTE_DECIDED_HEADING = "決まったこと";

/** 同じ日に委員長が理事者に述べた言葉（令和5年9月の議第103号から）の見出し。文言は指示書のとおり */
export const AFTER_VOTE_CONVEYED_HEADING = "委員長から理事者へ（同じ日）";

/** 討議をするかを起立で決めた所（令和5年9月の議第83号・認第1号・認第5号から）の塊の見出しと、その下の1文。文言は指示書のとおり */
export const PROPOSAL_HEADING = "委員間討議の申出";
export const PROPOSAL_NOTE = "委員間討議をするかどうかを、起立で決めています。";

/**
 * 請願の審査（令和5年6月の請願第1号。2026-12-18、令和5年 第11段階）の塊の見出しと、参考人招致の回の下の2文。
 * 文言は指示書のとおり（こちらの説明は、参考人招致の2文だけ）
 */
export const PETITION_HEARING_NOTE =
  "請願者を参考人として招き、説明を聞いて、質疑をした回です。請願者の氏名は載せていません。";
export const PETITION_VOTE_HEADING = "採決";
export const PETITION_HEARING_UNANSWERED_HEADING = "答えの無い発言";
export const PETITION_UNANSWERED_HEADING = "答えの無い問い";
export const PETITION_EXPLANATION_LABEL = `${PETITIONER_ROLE}の説明の要約`;

export function petitionRontenHeading(date: string): string {
  return `論点整理（${formatReiwaDate(date)}）`;
}
export function petitionHearingHeading(date: string): string {
  return `参考人招致（${formatReiwaDate(date)}）`;
}
export function petitionSecondRontenHeading(date: string): string {
  return `2回目の論点整理（${formatReiwaDate(date)}）`;
}
export function petitionQuestioningHeading(date: string): string {
  return `${INTRODUCER_ROLE}への質疑（${formatReiwaDate(date)}）`;
}

/**
 * 日付を並べる（同じ年と月は2つ目から省く）：["2023-06-06", "2023-06-14"] → 「令和5年6月6日・14日」。
 * 年が同じで月が違えば年だけ省く（「令和5年6月30日・7月3日」）
 */
export function joinReiwaDates(dates: string[]): string {
  let prev: RegExpExecArray | null = null;
  return dates
    .map((d) => {
      const full = formatReiwaDate(d);
      const m = /^(令和\d+年)(\d+月)(\d+日)$/.exec(full);
      let out = full;
      if (m && prev) {
        if (m[1] === prev[1] && m[2] === prev[2]) out = m[3];
        else if (m[1] === prev[1]) out = `${m[2]}${m[3]}`;
      }
      prev = m;
      return out;
    })
    .join("・");
}

/** 答えの無い発言・問いの話し手の札（委員は「益田大輔委員」、請願者は「請願者（参考人）」） */
function unansweredLabel(x: CommitteePetitionUnanswered): string {
  return x.speaker_is_member ? `${x.speaker}委員` : x.speaker;
}

/** 請願の審査の答え（請願者・紹介議員）の画面の形。紹介議員は名前の札を付ける（「坂下美千代委員」） */
function petitionAnswerView(
  a: CommitteeAnswer
): CommitteeExchangeView["answers"][number] {
  return {
    role: a.role,
    summary: a.summary,
    dateNote: null,
    petition: true,
    name: a.speaker ? `${a.speaker}委員` : "",
  };
}

/**
 * 請願の審査の、頭のまとめの行（委員会の名前の次から）：
 * 「論点整理：2回（令和5年6月6日・14日）」「参考人招致：令和5年6月14日（請願者への問い 14、紹介議員への問い 1）」
 * 「審査：令和5年6月16日」「質疑：12問（答えたのは紹介議員）」「委員間討議：あり」「結果：不採択」。
 * 理事者への質疑の行は作らない（答えた人の札で分かる）
 */
export function petitionSummaryLines(
  record: CommitteeReviewRecord,
  pt: CommitteePetition
): string[] {
  const r = record.review;
  const lines: string[] = [];
  const rounds = r.ronten_rounds ?? [];
  if (rounds.length > 0) {
    lines.push(
      `論点整理：${rounds.length}回（${joinReiwaDates(rounds.map((x) => x.date))}）`
    );
  } else if (record.ronten_date) {
    lines.push(`論点整理：${formatReiwaDate(record.ronten_date)}`);
  }
  const toPetitioner = pt.hearing.exchanges.filter((e) =>
    e.answers.some((a) => a.role === PETITIONER_ROLE)
  ).length;
  const toIntroducer = pt.hearing.exchanges.filter((e) =>
    e.answers.some((a) => a.role === INTRODUCER_ROLE)
  ).length;
  lines.push(
    `参考人招致：${formatReiwaDate(pt.hearing.date)}（請願者への問い ${toPetitioner}、紹介議員への問い ${toIntroducer}）`
  );
  if (record.shinsa_dates.length > 0) {
    lines.push(`審査：${record.shinsa_dates.map(formatReiwaDate).join("、")}`);
  }
  const roles = [
    ...new Set(r.exchanges.flatMap((e) => e.answers.map((a) => a.role))),
  ];
  const count = r.exchanges.length + pt.unanswered.length;
  lines.push(
    `質疑：${count}問${roles.length > 0 ? `（答えたのは${roles.join("・")}）` : ""}`
  );
  if (r.discussion.held) {
    lines.push("委員間討議：あり");
  } else if (r.discussion.quotes.length > 0) {
    lines.push(`委員間討議：${discussionQuotedJoin(r.discussion.quotes)}`);
  }
  lines.push(`結果：${pt.result}`);
  return lines;
}

/** 請願の審査の塊（記録の日の順）。委員長の言葉は記録の字のまま「」で、〔…〕の行は字のまま */
function buildPetitionView(
  record: CommitteeReviewRecord,
  pt: CommitteePetition,
  exchanges: CommitteeExchangeView[]
): CommitteePetitionView {
  const r = record.review;
  const rounds = r.ronten_rounds ?? [];
  const first = rounds[0] ?? null;
  const second = rounds[1] ?? null;
  const hearingExchanges: CommitteeExchangeView[] = pt.hearing.exchanges.map(
    (e) => ({
      key: e.no,
      no: e.no,
      questioner: `${e.questioner}${e.questioner_title}`,
      questionerCommittee: null,
      aboutBills: null,
      pointLabels: [],
      question: e.question,
      answers: e.answers.map(petitionAnswerView),
      untouched: null,
      chairBefore: [],
      chairDuring: [],
      chairBeforeAnswer: [],
      chairBetween: [],
      chairAfter: [],
    })
  );
  const shinsaDate = record.shinsa_dates[record.shinsa_dates.length - 1] ?? "";
  return {
    ronten: first
      ? {
          heading: petitionRontenHeading(first.date),
          sources: first.sources.map((x) => `「${x}」`),
        }
      : record.ronten_date
        ? {
            heading: petitionRontenHeading(record.ronten_date),
            sources: r.ronten_sources.map((x) => `「${x}」`),
          }
        : null,
    hearing: {
      heading: petitionHearingHeading(pt.hearing.date),
      note: PETITION_HEARING_NOTE,
      openingLine: `委員長：${quotedJoin(pt.hearing.opening)}`,
      explanation: {
        label: PETITION_EXPLANATION_LABEL,
        summary: pt.hearing.explanation.summary,
      },
      exchangesLabel: `問いと答えの要約（記録の順）　${hearingExchanges.length}`,
      exchanges: hearingExchanges,
      unanswered:
        pt.hearing.unanswered.length > 0
          ? {
              heading: PETITION_HEARING_UNANSWERED_HEADING,
              speakers: pt.hearing.unanswered.map(unansweredLabel),
            }
          : null,
      closingLine: `委員長：${quotedJoin(pt.hearing.closing)}`,
    },
    secondRonten: second
      ? {
          heading: petitionSecondRontenHeading(second.date),
          sources: second.sources.map((x) => `「${x}」`),
          statements: pt.ronten_more_statements.map((x) => ({
            no: x.no,
            speaker: `${x.speaker}委員`,
            summary: x.summary,
          })),
        }
      : null,
    questioning: {
      heading: petitionQuestioningHeading(shinsaDate),
      openingLine: `委員長：${quotedJoin(pt.opening)}`,
      exchangesLabel: `質疑と答えの要約（記録の順）　${exchanges.length + pt.unanswered.length}問`,
      exchanges,
      unanswered:
        pt.unanswered.length > 0
          ? {
              heading: PETITION_UNANSWERED_HEADING,
              speakers: pt.unanswered.map(unansweredLabel),
            }
          : null,
      closeLine: `委員長：「${pt.close}」`,
    },
    vote: {
      heading: PETITION_VOTE_HEADING,
      badge: pt.result,
      lines: r.results.map((x) => (x.startsWith("〔") ? x : `「${x}」`)),
    },
  };
}

/** 委員の発言の話し手の札：「水野千惠子委員」。副委員長の ○ の発言（speaker_title）は「西本泰輝副委員長」 */
function memberLabel(x: { speaker: string; speaker_title?: string }): string {
  return `${x.speaker}${x.speaker_title ?? "委員"}`;
}

/** 翌日の言葉の見出し：「令和6年3月22日の委員会のはじめに」 */
export function afterVoteNextDayHeading(date: string): string {
  return `${formatReiwaDate(date)}の委員会のはじめに`;
}

/** 議案の結果でない採決（result_kinds）の、結果の行の見出し。表に無い種類は種類の名前のまま */
export const RESULT_KIND_HEADINGS: Record<string, string> = {
  継続審査の採決: "継続審査とするかの採決",
};

/**
 * 連合審査会で説明と質疑をした議案（令和6年12月の議第100号）の注記。記録に無いことは足さない：
 * 連合審査会の名前と日、出席した委員の委員会の数（問いをした委員の委員会を数える）、
 * 付託された委員会の審査の日に質疑が無かったこと（委員長の言葉）、委員間討議があったか
 */
export function rengouNote(input: {
  rengouName: string;
  rengouDate: string;
  committeeName: string;
  shinsaDate: string | null;
  committeeCount: number;
  discussionHeld: boolean;
}): string {
  const day =
    input.shinsaDate === null || input.shinsaDate === input.rengouDate
      ? "同じ日の"
      : `${formatReiwaDate(input.shinsaDate)}の`;
  return (
    `この議案の説明と質疑は、${formatReiwaDate(input.rengouDate)}の${input.rengouName}（${input.committeeCount}つの委員会の委員が出席）で行われました。` +
    `${day}${input.committeeName}では質疑は無く、${input.discussionHeld ? "委員間討議と採決" : "採決"}が行われました。`
  );
}

/**
 * 閉会中の継続審査になった議案（令和6年9月の議第97・98号）の注記。日付と会期の名前は review.keizoku と審査の日から出す：
 * 「この議案は、令和6年9月26日の本会議で閉会中の継続審査となり、委員会の審査は閉会中の令和6年10月18日に行われました。
 * 本会議の採決は、次の会期（令和6年第5回定例会）の12月2日です。」（採決の日は、審査の日と同じ年なら年を省く）
 */
export function keizokuNote(input: {
  decisionDate: string;
  shinsaDate: string;
  voteDate: string;
  voteSession: string;
}): string {
  const vote = formatReiwaDate(input.voteDate);
  const shinsaYear = /^令和\d+年/.exec(formatReiwaDate(input.shinsaDate))?.[0];
  const voteDay =
    shinsaYear && vote.startsWith(shinsaYear) && vote !== shinsaYear
      ? vote.slice(shinsaYear.length)
      : vote;
  return (
    `この議案は、${formatReiwaDate(input.decisionDate)}の本会議で閉会中の継続審査となり、` +
    `委員会の審査は閉会中の${formatReiwaDate(input.shinsaDate)}に行われました。` +
    `本会議の採決は、次の会期（${input.voteSession}）の${voteDay}です。`
  );
}

/** 1〜20 を丸数字に（それより大きいものは数字のまま） */
export function circledNumber(n: number): string {
  return n >= 1 && n <= CIRCLED.length ? CIRCLED[n - 1] : String(n);
}

/** "2026-03-11" → "令和8年3月11日"（令和だけ。2019-05-01 以後） */
export function formatReiwaDate(iso: string): string {
  const m = /^(\d{4})-(\d{2})-(\d{2})$/.exec(iso);
  if (!m) return iso;
  const year = Number(m[1]) - 2018;
  return `令和${year}年${Number(m[2])}月${Number(m[3])}日`;
}

function countLabel(count: number): string {
  return count === 0 ? "質疑は記録に見当たらない" : `${count}問`;
}

function quoted(list: string[]): string {
  return list.map((q) => `「${q}」`).join("、");
}

/** 「…」「…」（あいだに読点を入れない） */
function quotedJoin(list: string[]): string {
  return list.map((q) => `「${q}」`).join("");
}

/**
 * 委員間討議の委員長の言葉の行。〔「なし」と呼ぶ者あり〕のような〔…〕の行は「」に入れず、記録の字のまま
 * （「省略」の言葉が無く、申出を尋ねた行と「なし」の行を持つ議案。令和5年12月の議第105・111・115号。2026-12-18）。
 * 〔…〕の行が無い議案は quotedJoin と同じ
 */
function discussionQuotedJoin(list: string[]): string {
  return list.map((q) => (q.startsWith("〔") ? q : `「${q}」`)).join("");
}

/**
 * どの議案についての問いかの札（令和5年12月の指定管理者の一括審査2つ。2026-12-18）。
 * いま見ている議案についての問いは「この議案（議第145号）についての問い」（目立つ色）、
 * ほかの議案についての問いは「議第143号（飛騨たかね工房　ほか2施設）についての問い」（控えめな色。かっこの中は件名のかっこの中）。
 * 2つにまたがる問いは、番号を「と」で並べる（まとまりの順）
 */
export function aboutBillsTag(
  bills: string[],
  labels: Record<string, string>,
  currentBill: string | null
): { label: string; self: boolean } {
  const self = currentBill !== null && bills.includes(currentBill);
  const names = bills.map((n) =>
    n === currentBill
      ? `この議案（${n}）`
      : labels[n]
        ? `${n}（${labels[n]}）`
        : n
  );
  return { label: `${names.join("と")}についての問い`, self };
}

/** 一括審査の議案の呼び方：続き番号なら「議第136号から議第162号まで」、そうでなければ「、」でつなぐ */
function jointBillsRange(bills: string[]): string {
  const m = bills.map((b) => /^(\D+)(\d+)号$/.exec(b));
  const consecutive =
    bills.length >= 3 &&
    m.every(
      (x, i) =>
        x !== null &&
        x[1] === m[0]?.[1] &&
        Number(x[2]) === Number(m[0]?.[2]) + i
    );
  return consecutive
    ? `${bills[0]}から${bills[bills.length - 1]}まで`
    : bills.join("、");
}

/** どの議案についての問いかの札がある一括審査の、質疑の欄の頭の説明。件数と番号はまとまりから */
export function aboutBillsNote(jointBills: string[]): string {
  return (
    `この質疑は、${jointBillsRange(jointBills)}の${jointBills.length}件を一括して審査したものです。` +
    "問いか答弁に議案番号か施設の名前が出ているものにだけ、どの議案についての問いかの札を付けています。" +
    "札の無い問いは、全体についての問いか、どの議案についての問いかが記録の字から決まらない問いです。"
  );
}

/**
 * 説明の下の数の1行：「この議案についての問い：14（一括審査の質疑57のうち）」。
 * 0のときは「この議案を名指しした問いは、記録に見当たりません（27件を一括した質疑57は、下に並べています）」
 */
export function aboutBillsCountLine(
  count: number,
  total: number,
  billCount: number
): string {
  return count > 0
    ? `この議案についての問い：${count}（一括審査の質疑${total}のうち）`
    : `この議案を名指しした問いは、記録に見当たりません（${billCount}件を一括した質疑${total}は、下に並べています）`;
}

/** 札の一覧から、議案ごとの「その議案についての問い」の数（2つにまたがる問いは、どちらにも数える） */
export function aboutBillsCount(
  about: CommitteeAboutBills,
  billNumber: string
): number {
  return about.tagged.filter((x) => x.includes(billNumber)).length;
}

/**
 * DB の review を、欄の部品に渡す形にする。
 * billNumber は、いま見ている議案の番号（どの議案についての問いかの札がある一括審査で、「この議案」の札と数に使う。
 * 区切りを持つ議案では、質疑の区切りの見出しの頭に付ける。ほかの審査では使わない）
 */
export function buildCommitteeReviewView(
  record: CommitteeReviewRecord,
  billNumber: string | null = null
): CommitteeReviewView {
  const r = record.review;
  // どの議案についての問いかの札（令和5年12月の指定管理者の一括審査2つ）。札が無い審査は null で、画面は前のまま
  const about =
    r.about_bills && r.joint_bills.length > 1 ? r.about_bills : null;
  const currentBill =
    about && billNumber && r.joint_bills.includes(billNumber)
      ? billNumber
      : null;
  const summaryLines: string[] = [record.committee_name];
  // 請願の審査（令和5年6月の請願第1号）だけ、頭のまとめの行を請願の形にする。ほかの審査は前のまま
  const pt = r.petition ?? null;
  // 論点整理の回が2つある一括審査（令和7年6月の議第63・68・69号）だけ、回ごとの日と議案を並べる
  const rounds =
    r.ronten_rounds && r.ronten_rounds.length > 0 ? r.ronten_rounds : null;
  // 別の委員会の論点整理の回がある議案（議第100号）は、同じ日の回を1つにまとめ、委員会を並べる：
  // 「論点整理：令和6年12月5日（産業建設委員会・総務環境委員会）」
  const roundsByCommittee = rounds?.some((x) => x.committee) ?? false;
  if (pt) {
    summaryLines.push(...petitionSummaryLines(record, pt));
  } else if (rounds && roundsByCommittee) {
    const byDate = new Map<string, string[]>();
    for (const x of rounds) {
      const list = byDate.get(x.date) ?? [];
      if (x.committee && !list.includes(x.committee)) list.push(x.committee);
      byDate.set(x.date, list);
    }
    summaryLines.push(
      `論点整理：${[...byDate.entries()].map(([d, cs]) => `${formatReiwaDate(d)}（${cs.join("・")}）`).join("、")}`
    );
  } else if (rounds) {
    summaryLines.push(`論点整理：${rounds.map(rontenRoundLabel).join("、")}`);
  } else if (record.ronten_date) {
    summaryLines.push(`論点整理：${formatReiwaDate(record.ronten_date)}`);
  }
  if (!pt && record.shinsa_dates.length > 0) {
    summaryLines.push(
      `審査：${record.shinsa_dates.map(formatReiwaDate).join("、")}`
    );
  }
  if (r.joint_bills.length > 1) {
    const n = r.joint_bills.length;
    summaryLines.push(
      `一括審査：${r.joint_bills.join("、")}（この${n}件は一括して審査されました。論点と質疑は${n}件に共通です）`
    );
  }
  // 回ごとに本会議の質疑の言葉が違う議案（令和6年12月の議第106号・議第100号）は、回ごとに1行
  const roundHonkaigi =
    rounds?.some((x) => x.honkaigi_shitsugi !== undefined) ?? false;
  if (pt) {
    // 請願の審査：本会議の質疑の行は出さない（請願は紹介議員の補足説明で、本会議の質疑の言葉が無い）
  } else if (rounds && roundHonkaigi) {
    // 同じ日の論点整理の回が2つ以上あるとき（令和5年12月の議第106〜108号。3つとも12月6日）だけ、回の議案番号を添える
    const roundLabel = (x: CommitteeRontenRound): string => {
      const name = rontenRoundName(x);
      const same = rounds.filter((y) => rontenRoundName(y) === name).length;
      return same > 1 ? `${name}・${x.bills.join("・")}` : name;
    };
    for (const x of rounds) {
      summaryLines.push(
        x.honkaigi_shitsugi
          ? `本会議の質疑（${roundLabel(x)}）：「${x.honkaigi_shitsugi}」`
          : `本会議の質疑（${roundLabel(x)}）：論点整理の回の記録に、本会議の質疑についての言葉はありません。`
      );
    }
  } else if (r.honkaigi_shitsugi) {
    summaryLines.push(`本会議の質疑：「${r.honkaigi_shitsugi}」`);
  } else if (r.has_ronten !== false) {
    // 論点整理の回があって、本会議の質疑についての言葉が無いときだけ（論点整理の回が無い委員会は出さない）
    summaryLines.push(NO_HONKAIGI_SHITSUGI_LINE);
  }
  // 連合審査会の議案（議第100号）：付託された委員会の審査の日の、説明を省いた言葉と質疑が無かった言葉（記録の文字のまま）
  if (r.rengou) {
    summaryLines.push(
      `${record.committee_name}での説明と質疑：${quotedJoin([r.rengou.skipped_explanation, r.rengou.no_question_words])}`
    );
  }
  const proposal = r.discussion.proposal ?? null;
  if (pt) {
    // 請願の審査：委員間討議と結果の行は petitionSummaryLines が出した。採決の言葉は「採決」の塊に記録の字のまま
  } else if (r.discussion.quotes.length > 0) {
    summaryLines.push(
      `委員間討議：${discussionQuotedJoin(r.discussion.quotes)}`
    );
  } else if (proposal?.result === "not_held" && proposal.standing.length > 0) {
    // 討議をするかを起立で決めて、しなかった議案（令和5年9月の認第1号・認第5号）：起立の結果の言葉を、記録の字のまま「」で
    // （こちらの言葉で言いかえない）。区切りのある議案（認第1号）も、ここ（全体の欄）に出る
    summaryLines.push(
      `委員間討議：「${proposal.standing[proposal.standing.length - 1]}」`
    );
  }
  if (!pt && r.results.length > 0) {
    if (r.result_kinds && r.result_kinds.length === r.results.length) {
      // 議案の結果でない採決（議第100号の継続審査の採決）がある議案：記録の順のまま、続く同じ種類の行を1行にまとめ、
      // 議案の結果でない採決には見出し（「継続審査とするかの採決」）を付ける。議案の結果は「結果」
      const kinds = r.result_kinds;
      let i = 0;
      while (i < r.results.length) {
        const kind = kinds[i];
        let j = i;
        while (j < r.results.length && kinds[j] === kind) j++;
        const heading =
          kind === null ? "結果" : (RESULT_KIND_HEADINGS[kind] ?? kind);
        summaryLines.push(`${heading}：${quotedJoin(r.results.slice(i, j))}`);
        i = j;
      }
    } else {
      summaryLines.push(`結果：${quotedJoin(r.results)}`);
    }
  }
  // 採決のあとの委員長の言葉（令和6年9月の議第97・98号・議第91号・認第1号から。ある議案だけ）：結果のすぐ下に、記録の字のまま
  if (r.chair_after && r.chair_after.length > 0) {
    summaryLines.push(`${CHAIR_AFTER_HEADING}：${quotedJoin(r.chair_after)}`);
  }

  const points: CommitteePointRow[] = r.points.map((p) => ({
    label: `${circledNumber(p.no)} ${p.text}`,
    missing: p.missing,
    count: p.count,
    countLabel: countLabel(p.count),
    questioners: p.questioners.join("、"),
    related: p.related.map((x) => ({
      speaker: x.speaker_is_member ? `${x.speaker}委員` : x.speaker,
      quote: x.quote,
    })),
    // 別の委員会の論点整理の回がある議案（議第100号）は、回の列の代わりに委員会ごとに分けるので、回の名前を持たない
    round:
      rounds && !roundsByCommittee && p.round && rounds[p.round - 1]
        ? rontenRoundLabel(rounds[p.round - 1])
        : null,
  }));
  // 論点を委員会ごとに分ける（議第100号。委員会は論点の並びの順。番号は通しのまま）
  let pointGroups: CommitteePointGroup[] | null = null;
  if (r.points.some((p) => p.committee)) {
    const byCommittee = new Map<string, CommitteePointRow[]>();
    r.points.forEach((p, i) => {
      const key = p.committee ?? record.committee_name;
      const list = byCommittee.get(key) ?? [];
      list.push(points[i]);
      byCommittee.set(key, list);
    });
    pointGroups = [...byCommittee.entries()].map(([c, list]) => ({
      heading: pointGroupHeading(c),
      points: list,
    }));
  }

  const other =
    r.other && r.other.count > 0
      ? {
          countLabel: countLabel(r.other.count),
          questioners: r.other.questioners.join("、"),
        }
      : null;

  const exchanges = r.exchanges.map((e) => ({
    key: e.no,
    // 区切りを持つ議案は、区切りの中の番号を出す
    no: e.part_no ?? e.no,
    questioner: `${e.questioner}${e.questioner_title}`,
    // 連合審査会の議案（議第100号）だけ：問いをした委員の委員会の札
    questionerCommittee: e.questioner_committee ?? null,
    aboutBills:
      about && e.about_bills && e.about_bills.length > 0
        ? aboutBillsTag(e.about_bills, about.labels, currentBill)
        : null,
    // 論点が無い議案は「論点のほか」も無いので、札を付けない。論点整理の回が無い委員会も付けない
    pointLabels:
      r.has_ronten === false
        ? []
        : e.points.length > 0
          ? e.points.map((n) => `論点${circledNumber(n)}`)
          : r.points.length > 0
            ? ["論点のほか"]
            : [],
    question: e.question_is_quote ? `「${e.question}」` : e.question,
    // 請願の審査の答え（紹介議員）は、種類と名前の札（理事者の答弁と見分ける）。ほかの答弁は前のまま
    answers: e.answers.map((a) =>
      pt
        ? petitionAnswerView(a)
        : {
            role: a.role,
            summary: a.summary,
            dateNote: a.date
              ? `${formatReiwaDate(a.date)}の委員会での答弁`
              : null,
          }
    ),
    untouched: e.untouched
      ? {
          asked: `問い：${quoted(e.untouched.asked)}`,
          answered: `答弁：${quoted(e.untouched.answered)}`,
        }
      : null,
    chairBefore: (e.chair ?? [])
      .filter((c) => c.position === "before")
      .map((c) => `委員長（問いの前に）：「${c.text}」`),
    chairDuring: (e.chair ?? [])
      .filter((c) => c.position === "during")
      .map((c) => `委員長（問いの途中で）：「${c.text}」`),
    chairBeforeAnswer: (e.chair ?? [])
      .filter((c) => c.position === "before_answer")
      .map((c) => `委員長（答弁の前に）：「${c.text}」`),
    chairBetween: (e.chair ?? [])
      .filter((c) => c.position === "between")
      .map((c) => ({
        afterAnswer: c.after_answer ?? 0,
        line: `委員長（答弁の途中で）：「${c.text}」`,
      })),
    chairAfter: (e.chair ?? [])
      .filter((c) => c.position === "after")
      .map((c) => `委員長（答弁のあとに）：「${c.text}」`),
  }));

  // 区切りを持つ議案（3月の議第28号）だけ：区切りの表と、区切りごとの質疑
  const parts = r.parts && r.parts.length > 0 ? r.parts : null;
  const partRows: CommitteePartRow[] | null = parts
    ? parts.map((p) => ({
        no: p.no,
        anchorId: committeePartAnchorId(p.no),
        label: p.label,
        dateLabel: formatReiwaDate(p.date),
        explainers:
          p.explainers.length > 0 ? p.explainers.join("、") : NO_EXPLAINER,
        countLabel: `${p.exchange_count}問`,
        questioners:
          p.exchange_count === 0 ? NO_QUESTIONER : p.questioners.join("、"),
      }))
    : null;
  const exchangeGroups: CommitteeExchangeGroup[] | null = parts
    ? parts.map((p) => {
        const list = exchanges.filter((_, i) => r.exchanges[i].part === p.no);
        return {
          no: p.no,
          anchorId: committeePartAnchorId(p.no),
          heading: `${billNumber ? `${billNumber}　` : ""}区切り${p.no}　${p.label}（${formatReiwaDate(p.date)}）　${list.length}問`,
          exchanges: list,
          // 質疑が無い区切りだけ、質疑が0問の議案と同じ2行
          noQuestionLines:
            list.length === 0 && p.no_question
              ? [NO_QUESTION_NOTE, `委員長：「${p.no_question}」`]
              : null,
        };
      })
    : null;

  const dates = [
    ...(rounds
      ? rounds.map((x) => x.date)
      : record.ronten_date
        ? [record.ronten_date]
        : []),
    ...record.shinsa_dates,
  ].map(formatReiwaDate);
  // 別の委員会の論点整理の回・連合審査会がある議案（議第100号）は、記録ごとに出典を分ける：
  // 「産業建設委員会記録（令和6年12月5日、令和6年12月17日）、総務環境委員会記録（令和6年12月5日）、…連合審査会記録（令和6年12月17日）」
  let sourceRecords = `${record.committee_name}記録（${dates.join("、")}）`;
  if (roundsByCommittee || r.rengou) {
    const byRecord = new Map<string, string[]>();
    const add = (name: string, d: string) => {
      const list = byRecord.get(name) ?? [];
      if (!list.includes(d)) list.push(d);
      byRecord.set(name, list);
    };
    byRecord.set(record.committee_name, []);
    for (const x of rounds ?? []) {
      add(x.committee ?? record.committee_name, x.date);
    }
    if (!rounds && record.ronten_date) {
      add(record.committee_name, record.ronten_date);
    }
    for (const d of record.shinsa_dates) add(record.committee_name, d);
    if (r.rengou) add(r.rengou.name, r.rengou.date);
    sourceRecords = [...byRecord.entries()]
      .map(
        ([name, ds]) => `${name}記録（${ds.map(formatReiwaDate).join("、")}）`
      )
      .join("、");
  }

  // 採決のあとの協議（令和6年3月の議第39号）。委員長の言葉と決まったことと翌日の言葉は記録の字のまま「」で
  const av = r.after_vote;
  let afterVote: CommitteeReviewView["afterVote"] = null;
  if (av) {
    // 翌日の言葉は、続く同じ役職の言葉を1行にまとめる（委員長、市長の順）。翌日の言葉が無い議案（議第103号）は空
    const nextDayLines: string[] = [];
    const words = av.next_day?.words ?? [];
    let k = 0;
    while (k < words.length) {
      const role = words[k].role;
      let j = k;
      while (j < words.length && words[j].role === role) j++;
      nextDayLines.push(
        `${role}：${quotedJoin(words.slice(k, j).map((x) => x.text))}`
      );
      k = j;
    }
    afterVote = {
      announcedLine:
        av.announced.length > 0
          ? `委員長（採決の前に）：${quotedJoin(av.announced)}`
          : null,
      badge: AFTER_VOTE_BADGE,
      heading: `「${av.opening}」`,
      statements: av.statements.map((x) =>
        "chair" in x
          ? { chair: true as const, text: `委員長：「${x.text}」` }
          : {
              no: x.no,
              speaker: x.speaker_is_member ? memberLabel(x) : x.speaker,
              summary: x.summary,
            }
      ),
      decidedHeading: AFTER_VOTE_DECIDED_HEADING,
      decidedLines: av.decided.map((x) =>
        x.startsWith("〔") ? x : `「${x}」`
      ),
      // 同じ日に委員長が理事者に述べた言葉（議第103号から。ある議案だけ）
      conveyed:
        av.conveyed && av.conveyed.words.length > 0
          ? {
              heading: AFTER_VOTE_CONVEYED_HEADING,
              lines: av.conveyed.words.map((x) => `「${x}」`),
            }
          : null,
      nextDayHeading: av.next_day
        ? afterVoteNextDayHeading(av.next_day.date)
        : null,
      nextDayLines,
    };
  }

  // 見出しの数は委員の発言だけ。委員長の言葉は数に入れず、番号も付けない
  const memberStatementCount = r.discussion.statements.filter(
    (x) => !("chair" in x)
  ).length;
  const discussion = r.discussion.held
    ? {
        label: `委員間討議の発言の要約（記録の順）　${memberStatementCount}`,
        statements: r.discussion.statements.map((x) =>
          "chair" in x
            ? { chair: true as const, text: `委員長：「${x.text}」` }
            : {
                no: x.no,
                speaker: memberLabel(x),
                summary: x.summary,
              }
        ),
        closing: r.discussion.closing ? `「${r.discussion.closing}」` : null,
      }
    : null;

  // 討議をするかを起立で決めた所（令和5年9月の議第83号・認第1号・認第5号から）：記録の順に、委員の発言（要約）と委員長の言葉（「」）、
  // 終わりに起立の行（起立を求めた言葉・〔賛成者起立〕・結果の言葉。記録の字のまま）
  const proposalView: CommitteeReviewView["proposal"] = proposal
    ? {
        heading: PROPOSAL_HEADING,
        note: PROPOSAL_NOTE,
        statements: proposal.statements.map((x) =>
          "chair" in x
            ? { chair: true as const, text: `委員長：「${x.text}」` }
            : { no: x.no, speaker: memberLabel(x), summary: x.summary }
        ),
        standingLine: `起立：${discussionQuotedJoin(proposal.standing)}`,
      }
    : null;

  return {
    committeeName: record.committee_name,
    summaryLines,
    notes: [
      // 閉会中の継続審査になった議案（議第97・98号）だけ、注記の頭に継続審査のことを書く
      ...(r.keizoku
        ? [
            keizokuNote({
              decisionDate: r.keizoku.decision.date,
              shinsaDate:
                record.shinsa_dates[record.shinsa_dates.length - 1] ?? "",
              voteDate: r.keizoku.vote.date,
              voteSession: r.keizoku.vote.session,
            }),
          ]
        : []),
      // 連合審査会の議案（議第100号）だけ、注記の頭に連合審査会のことを書く
      ...(r.rengou
        ? [
            rengouNote({
              rengouName: r.rengou.name,
              rengouDate: r.rengou.date,
              committeeName: record.committee_name,
              shinsaDate: record.shinsa_dates[0] ?? null,
              committeeCount: new Set(
                r.exchanges.flatMap((e) =>
                  e.questioner_committee ? [e.questioner_committee] : []
                )
              ).size,
              discussionHeld: r.discussion.held,
            }),
          ]
        : []),
      ...(parts
        ? COMMITTEE_REVIEW_NOTES_PARTS
        : r.has_ronten === false
          ? COMMITTEE_REVIEW_NOTES_NO_RONTEN
          : COMMITTEE_REVIEW_NOTES),
    ],
    rontenSources: r.ronten_sources.map((x) => `「${x}」`),
    rontenSourceGroups: rounds
      ? rounds.map((x) => ({
          heading: rontenRoundLabel(x),
          sources: x.sources.map((s) => `「${s}」`),
        }))
      : null,
    hasPointRounds: rounds !== null && !roundsByCommittee,
    hasPoints: r.points.length > 0,
    points,
    pointGroups,
    other,
    exchangesLabel: `質疑と答弁の要約（記録の順）　${r.exchanges.length}問`,
    aboutBillsIntro: about
      ? {
          note: aboutBillsNote(r.joint_bills),
          countLine: currentBill
            ? aboutBillsCountLine(
                aboutBillsCount(about, currentBill),
                r.exchanges.length,
                r.joint_bills.length
              )
            : null,
        }
      : null,
    exchanges,
    methodLine:
      parts && r.method ? `委員長が述べた審査の方法：「${r.method}」` : null,
    partRows,
    exchangeGroups,
    noQuestionLines:
      r.exchanges.length === 0 && r.no_question
        ? [NO_QUESTION_NOTE, `委員長：「${r.no_question}」`]
        : null,
    after:
      r.after && r.after.length > 0
        ? {
            heading: AFTER_HEADING,
            note: AFTER_NOTE,
            lines: r.after.map((x) => `${x.role}：${x.summary}`),
          }
        : null,
    afterVote,
    proposal: proposalView,
    petition: pt ? buildPetitionView(record, pt, exchanges) : null,
    discussion,
    sourceText: `出典：高山市議会 ${sourceRecords}。高山市議会の会議録検索システムで読めます。`,
  };
}

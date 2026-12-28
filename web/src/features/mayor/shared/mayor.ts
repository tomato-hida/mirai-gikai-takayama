/**
 * 高山市版: 市長の答弁のページ（/mayor と /mayor/<会期>）の組み立て（DB もデータのファイルも読まない。テストできるように分けてある）。
 *
 * - 答弁は索引（mayor-answers.generated.ts）から。会期の名前は DB から。DB に無い会期は出さない
 * - 確かめた「0」と、「まだ入っていない」「一部だけ」「もともと無い」を、別の字にする
 * - 多い・少ない、増えた・減った、良し悪しは書かない。順位も付けない（並びは会期の新しい順だけ）
 */
import { aboutBillsTag } from "@/features/bill-committee-review/shared/utils/build-committee-review-view";
import { reiwaDate } from "@/features/members/shared/members";
import type { MayorCommitteeExchange, MayorData, MayorSession } from "./types";

export const MAYOR_TITLE = "市長の答弁";

type SessionName = { slug: string | null; name: string };

export type NamedMayorSession = MayorSession & { name: string };

/** DB にある会期だけに、名前を付ける（並びは索引のまま。新しい順） */
export function nameSessions(
  data: MayorData,
  sessions: SessionName[]
): NamedMayorSession[] {
  const names = new Map(
    sessions.flatMap((s) => (s.slug ? [[s.slug, s.name] as const] : []))
  );
  return data.sessions.flatMap((s) => {
    const name = names.get(s.slug);
    return name ? [{ ...s, name }] : [];
  });
}

/** 会期のページがあるか（市長の答弁が1つでもある会期だけ） */
export function hasMayorPage(
  s: Pick<MayorSession, "question_answers" | "committee_answers">
): boolean {
  return s.question_answers > 0 || s.committee_answers > 0;
}

/** 会期のページがある会期の slug（サイトマップ用） */
export function mayorPageSlugs(data: MayorData): string[] {
  return data.sessions.filter(hasMayorPage).map((s) => s.slug);
}

/** 一般質問の答弁の1行 */
export function questionLine(
  s: Pick<MayorSession, "question_state" | "question_answers">
): string {
  if (s.question_state === "pending") {
    return "一般質問の答弁：まだ入っていません（入っているのは通告だけです）";
  }
  if (s.question_state === "none") {
    return "一般質問：このサイトに通告が入っていない会期です";
  }
  return s.question_answers > 0
    ? `一般質問の答弁 ${s.question_answers}`
    : "一般質問の答弁 0（入っている答弁に、市長が答えたものはありません）";
}

/** 委員会の答弁の1行 */
export function committeeLine(
  s: Pick<
    MayorSession,
    | "committee_state"
    | "committee_answers"
    | "referred_bills"
    | "reviewed_bills"
  >
): string {
  if (s.committee_state === "pending") {
    return "委員会の答弁：まだ入っていません";
  }
  if (s.committee_state === "none") {
    return "委員会：委員会に付託された議案が無い会期です";
  }
  if (s.committee_state === "partial") {
    const part = `委員会に付託された議案${s.referred_bills}件のうち、審査が入っているのは${s.reviewed_bills}件です`;
    return s.committee_answers > 0
      ? `委員会の答弁 ${s.committee_answers}（一部だけ入っています。${part}）`
      : `委員会の答弁：一部だけ入っています（${part}。その記録に、市長の答弁はありません）`;
  }
  return s.committee_answers > 0
    ? `委員会の答弁 ${s.committee_answers}`
    : "委員会の答弁 0（委員会に付託された議案の審査は全部入っています。その記録に、市長の答弁はありません）";
}

/** 頭の文。どの期間の記録かと、入っている数を、データから入れる */
export function mayorIntro(sessions: NamedMayorSession[]): string[] {
  const lines = [
    "一般質問と、委員会での議案の審査で、市長が答えた答弁の要約を、会期ごとに並べています。",
  ];
  const loaded = sessions.filter((s) => s.question_state === "loaded");
  if (loaded.length > 0) {
    const newest = loaded[0].name;
    const oldest = loaded[loaded.length - 1].name;
    const q = sessions.reduce((n, s) => n + s.question_answers, 0);
    const c = sessions.reduce((n, s) => n + s.committee_answers, 0);
    lines.push(
      `${oldest === newest ? newest : `${oldest}から${newest}まで`}の記録にある答弁です。入っているのは、一般質問の答弁${q}、委員会の答弁${c}です。`
    );
  }
  return lines;
}

/** 「入っていないもの」。会期の行はデータから、ほかは決まった文 */
export function missingLines(sessions: NamedMayorSession[]): string[] {
  const lines: string[] = [];
  for (const s of sessions) {
    if (s.question_state === "pending" && s.committee_state === "pending") {
      lines.push(`${s.name}の答弁は、まだ入っていません。`);
      continue;
    }
    if (s.question_state === "pending") {
      lines.push(`${s.name}の一般質問の答弁は、まだ入っていません。`);
    }
    if (s.committee_state === "pending") {
      lines.push(`${s.name}の委員会の答弁は、まだ入っていません。`);
    }
    if (s.committee_state === "partial") {
      lines.push(
        `${s.name}の委員会の審査は、一部だけです（委員会に付託された議案${s.referred_bills}件のうち${s.reviewed_bills}件）。`
      );
    }
  }
  return [
    ...lines,
    "会期のはじめと終わりの市長のあいさつ、市長がした予算などの議案の説明、本会議での議案の質疑への市長の答えは、入っていません。",
    "委員会は、付託された議案の審査だけです。議案ではない協議や報告での市長の発言は、入っていません。",
  ];
}

/** 数え方と、要約の読み方 */
export const MAYOR_NOTES = [
  "数は、答弁の要約1つを1と数えたものです。何件かの議案をまとめて審査した委員会の答弁は、まとまりで1と数え、その議案の名前を全部並べています。",
  "要約は、それぞれの一般質問のページと議案のページにあるものと同じ字です。一般質問の問いと、市長のほかの人の答弁は、そのページにあります。",
  "要約にある「今月」「本年」「昨年」「今年度」「来年度」は、質問や審査のあった日を基準にした言葉です。",
  "正確な発言は、高山市議会の会議録と委員会記録で確かめてください。",
] as const;

/** 「○○議員の一般質問（令和8年9月14日・1番目）」 */
export function questionHeading(q: {
  questioner: string;
  date: string;
  order: number;
}): string {
  return `${q.questioner}議員の一般質問（${reiwaDate(q.date)}・${q.order}番目）`;
}

/** 審査の日。2日以上なら「、」で並べる */
export function reviewDatesLabel(dates: string[]): string {
  return `${dates.map((d) => reiwaDate(d)).join("、")}の審査`;
}

/** 同じ問いに、市長のほかの人も答えているときの1行（そのページへのリンクにする） */
export const OTHER_ANSWERS_LINE = "この問いには、ほかの答弁もあります。";

/** 委員会の問いの、委員の名前・札・字（議案のページの吹き出しと同じ出し方） */
export function committeeQuestion(e: MayorCommitteeExchange): {
  text: string;
  questioner: string;
  committee: string | null;
  about: string | null;
} {
  return {
    text: e.question_is_quote ? `「${e.question}」` : e.question,
    questioner: `${e.questioner}${e.questioner_title}`,
    committee: e.questioner_committee ?? null,
    about: e.about_bills
      ? aboutBillsTag(e.about_bills.bills, e.about_bills.labels, null).label
      : null,
  };
}

/** 「ほかの答弁もあります」の先の議案。札があればその議案、無ければまとまりの1つ目 */
export function exchangeBillId(
  bills: { id: string; number: string }[],
  e: MayorCommitteeExchange
): string {
  const about = e.about_bills?.bills[0];
  return (bills.find((b) => b.number === about) ?? bills[0]).id;
}

/** 答弁の上に出す役職。再質問への答弁の書き方は、一般質問のページと同じ */
export function answerLabel(re: boolean): string {
  return re ? "市長（再質問への答弁）" : "市長";
}

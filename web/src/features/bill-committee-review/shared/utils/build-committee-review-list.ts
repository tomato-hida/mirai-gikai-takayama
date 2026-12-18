import {
  type CommitteeReviewListGroup,
  type CommitteeReviewListRecord,
  INTRODUCER_ROLE,
  PETITIONER_ROLE,
} from "../types";
import { formatReiwaDate } from "./build-committee-review-view";

/** 一覧のページの説明（3文。1文1行）。文言は指示書のとおり */
export const COMMITTEE_REVIEW_LIST_NOTES = [
  "委員会で審査した議案の一覧です。議案を押すと、その議案のページの「委員会の審査」に移ります。",
  "質疑の数は、委員の問いと、それへの答弁の組を1問と数えています。",
  "この一覧に無い議案は、まだ入れていないだけです。委員会の審査が無かったという意味ではありません。",
] as const;

/** 委員会の見出しの下の1行で、ひとかたまりどうしを分ける文字 */
export const SUMMARY_SEPARATOR = "　";

/**
 * 議案番号を並べるための鍵。「議第3号」「請願第1号」「9月請願第1号」のように
 * 「（前の言葉）第（数字）号」の形を、前の言葉と数字に分ける。
 * 議第を先に、そのほかは前の言葉の順。数字は数として比べる（議第3号 < 議第19号）。
 */
function billNumberKey(billNumber: string): [number, string, number] {
  const m = /^(.*?)第(\d+)号/.exec(billNumber);
  if (!m) return [2, billNumber, Number.MAX_SAFE_INTEGER];
  const prefix = m[1];
  return [prefix === "議" ? 0 : 1, prefix, Number(m[2])];
}

/** 議案番号の順に比べる */
export function compareBillNumber(a: string, b: string): number {
  const ka = billNumberKey(a);
  const kb = billNumberKey(b);
  if (ka[0] !== kb[0]) return ka[0] - kb[0];
  if (ka[1] !== kb[1]) return ka[1] < kb[1] ? -1 : 1;
  if (ka[2] !== kb[2]) return ka[2] - kb[2];
  return a < b ? -1 : a > b ? 1 : 0;
}

function uniqueSorted(dates: string[]): string[] {
  return [...new Set(dates)].sort();
}

/** 論点整理の回があって論点が0の議案の論点の欄（委員長が「論点はなし」と言った議案も、まとめに論点の言葉が無い議案も同じ言葉） */
export const NO_POINTS_LABEL = "論点の表なし";
/** 論点整理の回が無い委員会（予算決算特別委員会。論点整理の日が null で論点が0）の論点の欄 */
export const NO_RONTEN_LABEL = "論点整理の記録なし";
/** 一括審査のまとまりの行で、議案の下に出す言葉 */
export const JOINT_LABEL = "一括審査";
/** 委員間討議があった議案の、見出しの下に出す言葉 */
export const DISCUSSION_LABEL = "委員間討議あり";
/** 連合審査会で説明と質疑をした議案（令和6年12月の議第100号）の、見出しの下に出す言葉 */
export const RENGOU_LABEL = "連合審査会";

/** 請願の審査（令和5年6月の請願第1号。2026-12-18）の行の、種類の札と結果の頭の字 */
export const PETITION_LABEL = "請願の審査";
export function petitionResultLabel(result: string): string {
  return `結果：${result}`;
}

/** 閉会中の継続審査になった議案の行の札 */
export const KEIZOKU_LABEL = "閉会中の継続審査";

/**
 * 審査の区切りを持つ議案（3月の議第28号）の論点の欄：「論点整理の記録なし（審査の区切り 9つ）」。
 * 10以上は、論点の数と同じく「○個」（令和7年9月の認第1号は「審査の区切り 13個」）
 */
export function partsPointLabel(partCount: number): string {
  const n = partCount >= 10 ? `${partCount}個` : `${partCount}つ`;
  return `${NO_RONTEN_LABEL}（審査の区切り ${n}）`;
}

function pointLabel(r: CommitteeReviewListRecord): string {
  if (r.rontenDate === null && r.pointCount === 0) {
    return r.partCount > 0 ? partsPointLabel(r.partCount) : NO_RONTEN_LABEL;
  }
  if (r.pointCount === 0) return NO_POINTS_LABEL;
  // 10以上は「○つ」と読めないので「○個」（9以下は「○つ」のまま）
  const base = r.pointCount >= 10 ? `${r.pointCount}個` : `${r.pointCount}つ`;
  return r.noQuestionPointCount > 0
    ? `${base}（質疑が記録に見当たらないもの ${r.noQuestionPointCount}つ）`
    : base;
}

/**
 * 一覧の行を、委員会ごと（committee_order の順、同じ順なら名前の順）にまとめ、
 * その中を議案番号の順に並べる。一括審査のまとまり（joint_key が同じ）は1行にし、
 * 行の順はまとまりの中でいちばん若い議案番号で決める。数はまとまりで1回だけ数える。
 */
export function buildCommitteeReviewList(
  records: readonly CommitteeReviewListRecord[]
): CommitteeReviewListGroup[] {
  const byCommittee = new Map<string, CommitteeReviewListRecord[]>();
  for (const r of records) {
    const list = byCommittee.get(r.committeeName) ?? [];
    list.push(r);
    byCommittee.set(r.committeeName, list);
  }

  const groups = [...byCommittee.entries()].map(([committeeName, list]) => ({
    committeeName,
    order: Math.min(...list.map((r) => r.committeeOrder)),
    list: [...list].sort((a, b) =>
      compareBillNumber(a.billNumber, b.billNumber)
    ),
  }));
  groups.sort((a, b) =>
    a.order !== b.order
      ? a.order - b.order
      : a.committeeName < b.committeeName
        ? -1
        : a.committeeName > b.committeeName
          ? 1
          : 0
  );

  return groups.map(({ committeeName, list }) => {
    // 閉会中の継続審査の議案（議第97・98号）の日は、会期の外の日なので見出しには入れず、その行に出す
    const inSession = list.filter((r) => !r.keizoku);
    const ronten = uniqueSorted(
      inSession.flatMap((r) => (r.rontenDate ? [r.rontenDate] : []))
    );
    const shinsa = uniqueSorted(inSession.flatMap((r) => r.shinsaDates));
    // 一括審査のまとまりは1行に（list は議案番号の順なので、まとまりの最初の議案の位置に入る）
    const rowGroups = new Map<string, CommitteeReviewListRecord[]>();
    for (const r of list) {
      const key = r.jointKey ?? `bill:${r.billId}:${r.billNumber}`;
      const g = rowGroups.get(key) ?? [];
      g.push(r);
      rowGroups.set(key, g);
    }
    const total = [...rowGroups.values()].reduce(
      (n, g) => n + g[0].exchangeCount,
      0
    );
    const parts: string[] = [];
    if (ronten.length > 0) {
      parts.push(`論点整理：${ronten.map(formatReiwaDate).join("、")}`);
    }
    if (shinsa.length > 0) {
      parts.push(`審査：${shinsa.map(formatReiwaDate).join("、")}`);
    }
    parts.push(`${list.length}件・${total}問`);
    return {
      committeeName,
      billCount: list.length,
      exchangeTotal: total,
      summaryLine: parts.join(SUMMARY_SEPARATOR),
      summaryParts: parts,
      rows: [...rowGroups.entries()].map(([key, g]) => {
        const r = g[0];
        return {
          key,
          bills: g.map((x) => ({
            billId: x.billId,
            billNumber: x.billNumber,
            title: x.title,
          })),
          joint: r.jointKey !== null,
          discussion: r.discussionStatementCount > 0,
          rengou: g.some((x) => Boolean(x.rengouName)),
          keizokuDates: r.keizoku ? datesLine(r) : null,
          // 請願の審査の行だけ：種類の札と、委員会の採決の結果（「不採択」）。質疑の数は exchange_count（審査の日の問い）。
          // ほかの行は項目を持たない（前の一覧の行のまま）
          ...(r.petition
            ? {
                petition: {
                  label: PETITION_LABEL,
                  result: petitionResultLabel(r.petition.result),
                },
              }
            : {}),
          exchangeLabel: `${r.exchangeCount}問`,
          pointLabel: pointLabel(r),
          untouchedLabel:
            r.untouchedCount > 0 ? `${r.untouchedCount}問` : "なし",
        };
      }),
    };
  });
}

/** 会期ごとの委員会の審査の数（「AI で読む方へ」の会期ごとの入口に使う） */
export type CommitteeReviewSessionCounts = {
  /** 一覧のページの「○件」の和（議案の数。一括審査の議案も1件ずつ） */
  billCount: number;
  /** 一覧のページの「○問」の和（一括審査のまとまりは1回だけ） */
  exchangeTotal: number;
  /** 質疑が0問の議案の数（議案の数と同じ数え方。一括審査でも1件ずつ） */
  zeroQuestionBillCount: number;
  /**
   * 論点整理で出た論点の数（一覧の論点の欄の数の和。一括審査のまとまりは1回だけ。
   * 2つの委員会の論点整理の回がある議案（令和6年12月の議第100号）は、両方の論点）。
   * 論点整理の記録が無い委員会の議案は入れない
   */
  pointTotal: number;
  /** そのうち、質疑が記録に見当たらない論点の数（議案のページの論点の表で「質疑は記録に見当たらない」と出るもの） */
  missingPointTotal: number;
  /** 論点整理の記録が無い委員会（予算決算特別委員会など）の議案の数（一括審査でも1件ずつ） */
  noRontenBillCount: number;
};

/**
 * 会期ごとの委員会の審査の一覧のページの数を、委員会をまたいで足したもの
 * （「AI で読む方へ」の会期ごとの入口に使う。数え方は buildCommitteeReviewList のまま。数は書き込まずに数える）
 */
export function totalCommitteeReviewCounts(
  records: readonly CommitteeReviewListRecord[]
): CommitteeReviewSessionCounts {
  const total = buildCommitteeReviewList(records).reduce(
    (sum, g) => ({
      billCount: sum.billCount + g.billCount,
      exchangeTotal: sum.exchangeTotal + g.exchangeTotal,
    }),
    { billCount: 0, exchangeTotal: 0 }
  );
  // 論点はまとまり（joint_key が同じ行、委員会ごと）で1回だけ数える。一覧の行と同じまとめ方
  const seen = new Set<string>();
  let pointTotal = 0;
  let missingPointTotal = 0;
  for (const r of records) {
    if (r.rontenDate === null) continue;
    const key = `${r.committeeName}:${r.jointKey ?? `bill:${r.billId}:${r.billNumber}`}`;
    if (seen.has(key)) continue;
    seen.add(key);
    pointTotal += r.pointCount;
    missingPointTotal += r.noQuestionPointCount;
  }
  return {
    ...total,
    zeroQuestionBillCount: records.filter((r) => r.exchangeCount === 0).length,
    pointTotal,
    missingPointTotal,
    noRontenBillCount: records.filter((r) => r.rontenDate === null).length,
  };
}

/** どの議案についての問いかの札がある一括審査の、会期ごとの数（会期ごとの入口の1行。2026-12-18） */
export type AboutBillsSessionCounts = {
  /** 札がある一括審査のまとまりの数（委員会と joint_key で1回） */
  groupCount: number;
  /** そのまとまりの議案の数（1件ずつ） */
  billCount: number;
  /** そのうち、その議案を名指しした問い（札）が1つも無い議案の数 */
  unnamedBillCount: number;
};

/**
 * 会期の一覧の行から、どの議案についての問いかの札がある一括審査の数を数える。
 * 札がある一括審査が無い会期は null（0とは出さない。札を付けていないことと、名指しの問いが無いことを取り違えさせないため）
 */
export function aboutBillsSessionCounts(
  records: readonly CommitteeReviewListRecord[]
): AboutBillsSessionCounts | null {
  const rows = records.filter(
    (r) => Array.isArray(r.aboutBillsTagged) && r.jointKey !== null
  );
  if (rows.length === 0) return null;
  const groups = new Set(rows.map((r) => `${r.committeeName}:${r.jointKey}`));
  return {
    groupCount: groups.size,
    billCount: rows.length,
    unnamedBillCount: rows.filter(
      (r) => !(r.aboutBillsTagged ?? []).some((x) => x.includes(r.billNumber))
    ).length,
  };
}

/** 討議をするかを起立で決めた議案の、会期ごとの数（会期ごとの入口の1行。2026-12-18、令和5年 第7段階） */
export type ProposalSessionCounts = {
  /** 討議をするかを起立で決めた議案の数（1件ずつ） */
  billCount: number;
  /** そのうち、討議をした議案 */
  heldCount: number;
  /** そのうち、討議をしなかった議案 */
  notHeldCount: number;
};

/**
 * 会期の一覧の行から、討議をするかを起立で決めた議案の数を数える。そういう議案が無い会期は null（行を出さない。0とも出さない）
 */
export function proposalSessionCounts(
  records: readonly CommitteeReviewListRecord[]
): ProposalSessionCounts | null {
  const rows = records.filter(
    (r) => r.proposalResult === "held" || r.proposalResult === "not_held"
  );
  if (rows.length === 0) return null;
  const heldCount = rows.filter((r) => r.proposalResult === "held").length;
  return {
    billCount: rows.length,
    heldCount,
    notHeldCount: rows.length - heldCount,
  };
}

/** 請願の審査の、会期ごとの数（会期ごとの入口の1行。2026-12-18、令和5年 第11段階） */
export type PetitionSessionCounts = {
  /** 請願の審査の数（議案1件ずつ） */
  reviewCount: number;
  /** 参考人招致のやり取りの数（請願者への問いと紹介議員への問いの和。質疑の数には入れない） */
  hearingExchangeCount: number;
  /** 紹介議員への質疑の数（審査の日の問い。一覧の「○問」と同じ exchange_count） */
  questionCount: number;
};

/**
 * 一覧の行の、請願の審査の数（DB の review の petition.result と petition.hearing.exchanges から）。
 * 参考人招致のやり取りを、答えた人の種類（請願者・紹介議員）で数える
 */
export function petitionListCounts(
  result: string,
  hearingExchanges: readonly { answers: readonly { role: string }[] }[]
): NonNullable<CommitteeReviewListRecord["petition"]> {
  return {
    result,
    hearingPetitionerCount: hearingExchanges.filter((e) =>
      e.answers.some((a) => a.role === PETITIONER_ROLE)
    ).length,
    hearingIntroducerCount: hearingExchanges.filter((e) =>
      e.answers.some((a) => a.role === INTRODUCER_ROLE)
    ).length,
  };
}

/** 会期の一覧の行から、請願の審査の数を数える。請願の審査が無い会期は null（行を出さない。0とも出さない） */
export function petitionSessionCounts(
  records: readonly CommitteeReviewListRecord[]
): PetitionSessionCounts | null {
  const rows = records.filter((r) => r.petition);
  if (rows.length === 0) return null;
  return {
    reviewCount: rows.length,
    hearingExchangeCount: rows.reduce(
      (n, r) =>
        n +
        (r.petition?.hearingPetitionerCount ?? 0) +
        (r.petition?.hearingIntroducerCount ?? 0),
      0
    ),
    questionCount: rows.reduce((n, r) => n + r.exchangeCount, 0),
  };
}

/** 会期の一覧の行から、採決のあとの協議がある議案の番号（議案番号の順。重ねない） */
export function afterVoteBillNumbers(
  records: readonly CommitteeReviewListRecord[]
): string[] {
  return [
    ...new Set(records.filter((r) => r.afterVote).map((r) => r.billNumber)),
  ].sort(compareBillNumber);
}

/** 行の論点整理と審査の日（閉会中の継続審査の議案の行に出す）：「論点整理：令和6年10月11日　審査：令和6年10月18日」 */
function datesLine(r: CommitteeReviewListRecord): string {
  const parts: string[] = [];
  if (r.rontenDate) parts.push(`論点整理：${formatReiwaDate(r.rontenDate)}`);
  if (r.shinsaDates.length > 0) {
    parts.push(
      `審査：${uniqueSorted(r.shinsaDates).map(formatReiwaDate).join("、")}`
    );
  }
  return parts.join(SUMMARY_SEPARATOR);
}

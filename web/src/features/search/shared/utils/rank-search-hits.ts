import { compareBillNumberForSessionList } from "@/features/bills/shared/utils/sort-bills-for-session-list";
import { normalizeDigits } from "./normalize-search-query";

/** 高山市版: 議案・一般質問のそれぞれで、画面に出す件数の上限 */
export const SEARCH_RESULT_LIMIT = 50;

/** 検索に当たった議案（並べるのに要る列だけ） */
export type BillHit = {
  id: string;
  billNumber: string;
  /** 会期の開始日（YYYY-MM-DD）。会期が無ければ null */
  sessionStartDate: string | null;
};

/** 1つの言葉で当たった議案 */
export type BillTermHits = {
  /** 見出し・要約・件名・議案番号で当たったもの（同じ議案が何度出てもよい） */
  main: BillHit[];
  /** 委員会の審査の文で当たったもの */
  reviews: BillHit[];
};

/** 検索に当たった一般質問（並べるのに要る列だけ） */
export type QuestionHit = {
  id: string;
  sessionStartDate: string | null;
  sessionDay: number;
  questionOrder: number;
};

const compareText = (a: string, b: string) => (a < b ? -1 : a > b ? 1 : 0);

/** 会期の新しい順。会期の無いものは最後 */
function compareSessionNewestFirst(a: string | null, b: string | null): number {
  if (a === b) return 0;
  if (a === null) return 1;
  if (b === null) return -1;
  return compareText(b, a);
}

/**
 * 言葉ごとに当たった議案をまとめ、全部の言葉が当たったものだけを、出す順に並べて返す（件数は切らない）。
 *
 * 1. 議案番号が、打った言葉の全体と完全に同じもの（数字の全角・半角は区別しない）
 * 2. 全部の言葉が、見出し・要約・件名・議案番号で当たったもの
 * 3. そのほか（委員会の審査の文でだけ当たった言葉があるもの）
 *
 * それぞれの中は、会期の新しい順 → 議案番号の順 → id。
 * DB に入れた時刻（created_at）は、入れ直すと変わるので使わない。
 */
export function rankBillHits(
  hitsByTerm: readonly BillTermHits[],
  query: string
): BillHit[] {
  if (hitsByTerm.length === 0) return [];

  const terms = hitsByTerm.map(({ main, reviews }) => ({
    main: new Set(main.map((h) => h.id)),
    all: new Map([...reviews, ...main].map((h) => [h.id, h])),
  }));
  const target = normalizeDigits(query.trim());
  const groupOf = (hit: BillHit): number => {
    if (hit.billNumber !== "" && normalizeDigits(hit.billNumber) === target) {
      return 0;
    }
    return terms.every((t) => t.main.has(hit.id)) ? 1 : 2;
  };

  return [...terms[0].all.values()]
    .filter((hit) => terms.every((t) => t.all.has(hit.id)))
    .map((hit) => ({ hit, group: groupOf(hit) }))
    .sort(
      (a, b) =>
        a.group - b.group ||
        compareSessionNewestFirst(
          a.hit.sessionStartDate,
          b.hit.sessionStartDate
        ) ||
        compareBillNumberForSessionList(a.hit.billNumber, b.hit.billNumber) ||
        compareText(a.hit.id, b.hit.id)
    )
    .map(({ hit }) => hit);
}

/** 当たった一般質問を、会期の新しい順 → 質問の日 → その日の順番 → id に並べる（件数は切らない） */
export function rankQuestionHits(hits: readonly QuestionHit[]): QuestionHit[] {
  return [...hits].sort(
    (a, b) =>
      compareSessionNewestFirst(a.sessionStartDate, b.sessionStartDate) ||
      a.sessionDay - b.sessionDay ||
      a.questionOrder - b.questionOrder ||
      compareText(a.id, b.id)
  );
}

/** id の並びのとおりに、取ってきた行を並べる（取れなかった id は飛ばす） */
export function pickInOrder<T extends { id: string }>(
  ids: readonly string[],
  rows: readonly T[]
): T[] {
  const byId = new Map(rows.map((row) => [row.id, row]));
  return ids.flatMap((id) => byId.get(id) ?? []);
}

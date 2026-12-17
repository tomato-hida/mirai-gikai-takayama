/**
 * 高山市版: 会期の議案の一覧の並び順。
 *
 * 1. 状態（status_order の小さい順。null は最後。DB の ORDER BY ... ASC と同じ）
 * 2. 上程日（published_at の新しい順。null は先。DB の ORDER BY ... DESC と同じ）
 * 3. 上程議案一覧の順：議案の種類（報 → 認 → 議 → 発議 → 請願 → そのほか）、
 *    その中は番号の小さい順（数として比べる。議第75号 < 議第100号）
 * 4. 決まらなければ議案番号の字、id の順（入れ直しても変わらない値だけで決める）
 *
 * DB の並べ方（status_order → published_at）だけでは、同じ状態・同じ日の議案どうしの順が
 * DB の行の順まかせになり、seed のたびに変わることがあったため、取ってきたあとに並べ直す。
 */

/** 市の上程議案一覧の、議案の種類の並び */
export const BILL_KIND_ORDER = ["報", "認", "議", "発議", "請願"] as const;

type SortableBill = {
  id: string;
  bill_number: string;
  status_order: number | null;
  published_at: string | null;
};

/**
 * 議案番号を並べるための鍵。「議第100号」を [種類の順, 番号] に分ける。
 * 形に合わないもの・知らない種類は、知っている種類のあとに回す。
 */
export function billNumberSortKey(billNumber: string): [number, number] {
  const m = /^(.*?)第(\d+)号$/.exec(billNumber.trim());
  if (!m) return [BILL_KIND_ORDER.length, Number.MAX_SAFE_INTEGER];
  const kind = BILL_KIND_ORDER.indexOf(
    m[1] as (typeof BILL_KIND_ORDER)[number]
  );
  return [
    kind === -1 ? BILL_KIND_ORDER.length : kind,
    Number.parseInt(m[2], 10),
  ];
}

/** 上程議案一覧の順に、議案番号どうしを比べる */
export function compareBillNumberForSessionList(a: string, b: string): number {
  const [ka, na] = billNumberSortKey(a);
  const [kb, nb] = billNumberSortKey(b);
  if (ka !== kb) return ka - kb;
  if (na !== nb) return na - nb;
  return a < b ? -1 : a > b ? 1 : 0;
}

function timeOf(value: string | null): number | null {
  if (value === null) return null;
  const t = Date.parse(value);
  return Number.isNaN(t) ? null : t;
}

/** 会期の議案の一覧の順に、2つの議案を比べる */
export function compareBillsForSessionList(
  a: SortableBill,
  b: SortableBill
): number {
  // 1. 状態（小さい順。null は最後）
  if (a.status_order !== b.status_order) {
    if (a.status_order === null) return 1;
    if (b.status_order === null) return -1;
    return a.status_order - b.status_order;
  }

  // 2. 上程日（新しい順。null は先）
  const ta = timeOf(a.published_at);
  const tb = timeOf(b.published_at);
  if (ta !== tb) {
    if (ta === null) return -1;
    if (tb === null) return 1;
    return tb - ta;
  }

  // 3. 上程議案一覧の順
  const byNumber = compareBillNumberForSessionList(
    a.bill_number,
    b.bill_number
  );
  if (byNumber !== 0) return byNumber;

  // 4. id
  return a.id < b.id ? -1 : a.id > b.id ? 1 : 0;
}

/** 会期の議案の一覧の順に並べた、新しい配列を返す（もとの配列は変えない） */
export function sortBillsForSessionList<T extends SortableBill>(
  bills: readonly T[]
): T[] {
  return [...bills].sort(compareBillsForSessionList);
}

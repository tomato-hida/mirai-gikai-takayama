import type { BillSearchResult } from "../types/search-types";
import { normalizeDigits } from "./normalize-search-query";

export const BILL_SEARCH_LIMIT = 50;

/**
 * 複数の検索（見出し・要約、正式な件名・議案番号）の結果を1つにまとめる（高山市版で追加）。
 *
 * - 同じ議案（id）は最初に出てきたものだけを残す
 * - 議案番号が検索語と完全に一致する議案を先頭にする（数字の全角・半角は区別しない）
 * - それ以外は、渡された順（リストの順、リスト内の順）を保つ
 * - 最大 limit 件
 */
export function mergeBillSearchResults(
  lists: BillSearchResult[][],
  query: string,
  limit: number = BILL_SEARCH_LIMIT
): BillSearchResult[] {
  const seen = new Set<string>();
  const merged: BillSearchResult[] = [];
  for (const list of lists) {
    for (const bill of list) {
      if (seen.has(bill.id)) continue;
      seen.add(bill.id);
      merged.push(bill);
    }
  }

  const target = normalizeDigits(query.trim());
  const isExact = (bill: BillSearchResult) =>
    bill.billNumber !== "" && normalizeDigits(bill.billNumber) === target;

  return [
    ...merged.filter(isExact),
    ...merged.filter((bill) => !isExact(bill)),
  ].slice(0, limit);
}

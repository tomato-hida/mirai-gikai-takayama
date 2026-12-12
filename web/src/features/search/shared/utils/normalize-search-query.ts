import { buildSafeIlikePattern } from "./sanitize-search-query";

/**
 * 全角の数字（０〜９）を半角に直す。ほかの文字はそのまま。
 * 「議第７５号」のように全角で打たれた議案番号でも当たるようにするため（高山市版で追加）。
 */
export function normalizeDigits(query: string): string {
  return query.replace(/[０-９]/g, (c) =>
    String.fromCharCode(c.charCodeAt(0) - 0xfee0)
  );
}

/**
 * 検索に使う ILIKE パターンの一覧を返す。
 * 入力そのままと、数字を半角にそろえたものの両方（同じなら1つ）。
 * どちらも実効文字が残らなければ空配列。
 */
export function buildSearchPatterns(query: string): string[] {
  const patterns = [query, normalizeDigits(query)]
    .map((q) => buildSafeIlikePattern(q))
    .filter((p): p is string => p != null);
  return [...new Set(patterns)];
}

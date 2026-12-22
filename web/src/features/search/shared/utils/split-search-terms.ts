import { normalizeDigits } from "./normalize-search-query";
import { buildSafeIlikePattern } from "./sanitize-search-query";

/**
 * 高山市版: 検索の言葉の数の上限。言葉ごとに DB へ問い合わせるので、増えすぎないようにする。
 * 6つ目からは使わず、画面にそのことを出す。
 */
export const MAX_SEARCH_TERMS = 5;

export const TOO_MANY_SEARCH_TERMS_MESSAGE = `言葉は${MAX_SEARCH_TERMS}つまでで探しています。`;

/** 半角・全角の空白で区切り、記号だけの言葉と、同じ言葉の2つ目からを外す（数字の全角・半角は同じとみる） */
function uniqueTerms(query: string): string[] {
  const seen = new Set<string>();
  const terms: string[] = [];
  for (const term of query.split(/\s+/)) {
    const pattern = buildSafeIlikePattern(normalizeDigits(term));
    if (pattern === null || seen.has(pattern)) continue;
    seen.add(pattern);
    terms.push(term);
  }
  return terms;
}

/** 検索に使う言葉（多くて MAX_SEARCH_TERMS 個）。全部の言葉が入ったものを探す */
export function splitSearchTerms(query: string): string[] {
  return uniqueTerms(query).slice(0, MAX_SEARCH_TERMS);
}

/** 使わなかった言葉があるか */
export function hasTooManySearchTerms(query: string): boolean {
  return uniqueTerms(query).length > MAX_SEARCH_TERMS;
}

/**
 * 高山市版: 検索の言葉の長さの上限（2026-12-09）。
 * 長い言葉は DB への問い合わせの URL が長くなりすぎて失敗する（約300字で 500 になっていた）ので、
 * 上限を超えたら検索せずに案内を出す。数えるのは文字（サロゲートペアも1字）。
 */
export const MAX_SEARCH_QUERY_LENGTH = 100;

export const SEARCH_QUERY_TOO_LONG_MESSAGE = `検索の言葉は${MAX_SEARCH_QUERY_LENGTH}文字までにしてください。`;

export function isSearchQueryTooLong(query: string): boolean {
  return [...query].length > MAX_SEARCH_QUERY_LENGTH;
}

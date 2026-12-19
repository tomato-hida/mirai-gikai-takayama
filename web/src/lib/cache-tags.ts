/**
 * Next.js cache tags for revalidation
 */
export const CACHE_TAGS = {
  BILLS: "bills",
  COMMITTEE_MINUTES: "committee-minutes",
  COUNCIL_SESSIONS: "council-sessions",
  DIET_SESSIONS: "diet-sessions",
  GENERAL_QUESTIONS: "general-questions",
  INTERVIEW_CONFIGS: "interview-configs",
  PRESS_CONFERENCES: "press-conferences",
} as const;

export type CacheTag = (typeof CACHE_TAGS)[keyof typeof CACHE_TAGS];

export const ALL_CACHE_TAGS = Object.values(CACHE_TAGS);

/**
 * 高山市版: データの覚える時間（unstable_cache の revalidate）。30日（2026-12-19。運用 第3段階）。
 *
 * 議案・本文・タグ・委員会の審査・一般質問・会期は、seed でしか変わらない。変わったときは、seed のあとの
 * `/api/revalidate`（札で消す）で消える。覚える時間が短いと、時間が切れるたびに開かれたページの分が
 * Vercel の覚える仕組み（Runtime Cache）に書き込み直しになり、無料の枠（30日で20万単位。1単位は8KB）を使う。
 * 日付で中身が変わる読み取り（開会中の会期）は、日付を鍵に入れてある（getCurrentCouncilSession）。
 */
export const DATA_CACHE_REVALIDATE_SECONDS = 60 * 60 * 24 * 30;

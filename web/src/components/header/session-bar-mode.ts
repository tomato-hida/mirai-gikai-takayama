/**
 * 高山市版: ヘッダーの2段目に、どの段（議案／一般質問／委員会）を出すかを決める。
 *
 * - 一般質問のページ（/sessions/<slug>/questions とその下、/questions とその下の詳細）：
 *   見出し「一般質問」、一般質問が入っている会期だけ、押した先はその会期の一般質問
 * - 委員会の審査の一覧（/sessions/<slug>/committee-reviews、/committee-reviews）：
 *   見出し「委員会」、委員会の審査が入っている会期だけ、押した先はその会期の委員会の一覧
 * - それ以外：見出し「議案」、全部の会期、押した先はその会期の議案一覧
 *   （委員会の審査がある議案の詳細ページも、議案の段のまま）
 */

export type SessionBarMode = "bills" | "questions" | "committees";

/** 会期ごとの一般質問のページ */
const SESSION_QUESTIONS_RE = /^\/sessions\/[^/]+\/questions(\/|$)/;
/** 一般質問の入口（最新の会期へ移る）と、質問の詳細（/questions/<id>） */
const QUESTIONS_RE = /^\/questions(\/|$)/;
/** 会期ごとの委員会の審査の一覧 */
const SESSION_COMMITTEE_REVIEWS_RE =
  /^\/sessions\/[^/]+\/committee-reviews(\/|$)/;
/** 委員会の審査の入口（最新の会期へ移る） */
const COMMITTEE_REVIEWS_RE = /^\/committee-reviews(\/|$)/;

/** いま見ているページで、2段目の段を返す */
export function getSessionBarMode(pathname: string): SessionBarMode {
  if (SESSION_QUESTIONS_RE.test(pathname) || QUESTIONS_RE.test(pathname)) {
    return "questions";
  }
  if (
    SESSION_COMMITTEE_REVIEWS_RE.test(pathname) ||
    COMMITTEE_REVIEWS_RE.test(pathname)
  ) {
    return "committees";
  }
  return "bills";
}

type SessionLike = { id: string };

/**
 * 2段目に並べる会期を返す。並び（新しい順）は渡された順のまま。
 * 一般質問の段は、一般質問が入っている会期（questionSessionIds）だけ。
 * 委員会の段は、委員会の審査が入っている会期（committeeSessionIds）だけ。
 * どちらも、該当する会期が1つも無いときは議案の段に戻す
 */
export function selectSessionBar<T extends SessionLike>(
  pathname: string,
  sessions: readonly T[],
  questionSessionIds: readonly string[],
  generalQuestionsEnabled = true,
  committeeSessionIds: readonly string[] = []
): { mode: SessionBarMode; sessions: T[] } {
  const mode = getSessionBarMode(pathname);
  if (generalQuestionsEnabled && mode === "questions") {
    const withQuestions = filterSessionsWithQuestions(
      sessions,
      questionSessionIds
    );
    if (withQuestions.length > 0) {
      return { mode: "questions", sessions: withQuestions };
    }
  }
  if (mode === "committees") {
    const withReviews = filterSessionsByIds(sessions, committeeSessionIds);
    if (withReviews.length > 0) {
      return { mode: "committees", sessions: withReviews };
    }
  }
  return { mode: "bills", sessions: [...sessions] };
}

/** 渡された id の会期だけを、渡された順のまま返す */
export function filterSessionsByIds<T extends SessionLike>(
  sessions: readonly T[],
  ids: readonly string[]
): T[] {
  const set = new Set(ids);
  return sessions.filter((s) => set.has(s.id));
}

/** 一般質問が入っている会期だけを、渡された順のまま返す */
export function filterSessionsWithQuestions<T extends SessionLike>(
  sessions: readonly T[],
  questionSessionIds: readonly string[]
): T[] {
  return filterSessionsByIds(sessions, questionSessionIds);
}

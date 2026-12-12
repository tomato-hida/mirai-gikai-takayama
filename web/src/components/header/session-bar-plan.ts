/**
 * 高山市版: ヘッダーの2段目（会期ごとの議案一覧への入口）と、3本線の中の議案一覧で、
 * 何件まで並べて、残りを何件とするかを決める。
 *
 * 画面の幅は JavaScript で測らず、Tailwind の幅の区切り（pc: / pcm: / pcl:）ごとに
 * 決めた数で分ける（サーバーと画面で表示が食い違わないようにするため）。
 */

/** 2段目を出す幅の区切り。pc: は 1000px、pcm: は 1280px、pcl: は 1400px 以上 */
export type SessionBarBreakpoint = "pc" | "pcm" | "pcl";

export const SESSION_BAR_BREAKPOINTS: readonly SessionBarBreakpoint[] = [
  "pc",
  "pcm",
  "pcl",
];

type BarRule = {
  /** 「ほか○件」を出すときに横に並べる数 */
  limit: number;
  /**
   * 残りが1件だけのとき、「ほか1件」にせず、その1件も横に並べるか。
   * pcl: は、5件を横に並べると 1400px で入らない（実測）ため並べない
   */
  showLastOne: boolean;
};

const BAR_RULES: Record<SessionBarBreakpoint, BarRule> = {
  pc: { limit: 2, showLastOne: true },
  pcm: { limit: 3, showLastOne: true },
  pcl: { limit: 4, showLastOne: false },
};

export type SessionPlan = {
  /** 先頭（新しい順）から横に並べる件数 */
  shown: number;
  /** 「ほか○件」にまとめる件数（0 なら「ほか」は出さない） */
  rest: number;
};

/** ヘッダーの2段目で、幅の区切りごとに何件まで並べ、残りが何件かを返す */
export function planSessionBar(
  total: number,
  breakpoint: SessionBarBreakpoint
): SessionPlan {
  const count = Math.max(0, total);
  const { limit, showLastOne } = BAR_RULES[breakpoint];
  const fitsAll = count <= limit || (showLastOne && count === limit + 1);
  if (fitsAll) return { shown: count, rest: 0 };
  return { shown: limit, rest: count - limit };
}

/** 3本線の中の議案一覧に並べる数 */
export const MENU_SESSION_LIMIT = 3;

/** 3本線の中の議案一覧で、何件まで並べ、残りが何件かを返す */
export function planMenuSessions(total: number): SessionPlan {
  const count = Math.max(0, total);
  const shown = Math.min(count, MENU_SESSION_LIMIT);
  return { shown, rest: count - shown };
}

/**
 * 高山市版: 当初予算の議案から「予算ナビ＠高山市」へのリンクの表。
 *
 * - 会期の slug と議案番号の組で持つ（議案番号は年ごとに1から振り直すので、番号だけでは決まらない。議案の id では持たない）
 * - どの会計かは、議案の件名で決める（番号の順で決めつけない）。足す前に、議案の総額と予算ナビの会計の額が合うかを見る
 * - 会計の名前は、予算ナビの画面の名前（予算書の名前ではない）
 * - 次の年度は、YOSAN_NAVI_ROWS に行を足す。1つの議案に2つ付けるときは、2行書く（書いた順に出る）
 */
const YOSAN_NAVI_BASE_URL =
  "https://tomato-hida.github.io/yosan-navi-takayama/";

interface YosanNaviRow {
  /** 会期の slug */
  sessionSlug: string;
  /** 議案番号（DB の bill_number と同じ字） */
  billNumber: string;
  /** 予算ナビの画面の会計の名前。一般会計（町の絵）は null */
  accountName: string | null;
  /** 予算ナビの中の場所 */
  path: string;
}

// biome-ignore format: 1つのリンクを1行で並べて、見くらべやすくする
export const YOSAN_NAVI_ROWS: readonly YosanNaviRow[] = [
  // 令和8年度の当初予算（令和8年第2回定例会（3月定例会））
  { sessionSlug: "reiwa8-03-teireikai", billNumber: "議第28号", accountName: null, path: "r8/index.html" },
  { sessionSlug: "reiwa8-03-teireikai", billNumber: "議第29号", accountName: "国民健康保険", path: "r8/kaikei/kokuho.html" },
  { sessionSlug: "reiwa8-03-teireikai", billNumber: "議第29号", accountName: "市の診療所", path: "r8/kaikei/shinryou.html" },
  { sessionSlug: "reiwa8-03-teireikai", billNumber: "議第30号", accountName: "魚や野菜の市場", path: "r8/kaikei/ichiba.html" },
  { sessionSlug: "reiwa8-03-teireikai", billNumber: "議第31号", accountName: "介護保険", path: "r8/kaikei/kaigo.html" },
  { sessionSlug: "reiwa8-03-teireikai", billNumber: "議第32号", accountName: "スキー場と駐車場", path: "r8/kaikei/kankou.html" },
  { sessionSlug: "reiwa8-03-teireikai", billNumber: "議第33号", accountName: "後期高齢者医療", path: "r8/kaikei/kouki.html" },
  { sessionSlug: "reiwa8-03-teireikai", billNumber: "議第34号", accountName: "水道", path: "r8/kaikei/suidou.html" },
  { sessionSlug: "reiwa8-03-teireikai", billNumber: "議第35号", accountName: "下水道", path: "r8/kaikei/gesuidou.html" },
];

export interface YosanNaviLink {
  label: string;
  href: string;
}

/** その議案に付ける、予算ナビへのリンク。表に無い議案・会期が分からない議案では空 */
export function getYosanNaviLinks(
  sessionSlug: string | null | undefined,
  billNumber: string | null | undefined
): YosanNaviLink[] {
  if (!sessionSlug || !billNumber) return [];
  return YOSAN_NAVI_ROWS.filter(
    (row) => row.sessionSlug === sessionSlug && row.billNumber === billNumber
  ).map((row) => ({
    label:
      row.accountName === null
        ? "町の絵で見る（予算ナビ＠高山市）"
        : `${row.accountName}の会計を見る（予算ナビ＠高山市）`,
    href: `${YOSAN_NAVI_BASE_URL}${row.path}`,
  }));
}

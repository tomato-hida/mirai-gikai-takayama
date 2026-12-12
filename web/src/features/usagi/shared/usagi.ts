/**
 * 高山市版: 隠れた遊び「真向兎」（高山陣屋の釘隠しの絵）。
 *
 * - 飾りの絵として出す（alt は空、aria-hidden。文字を付けない、リンクにしない）
 * - 出すか出さないか・どこに出すかは、サーバーの側で決める（兎のための JavaScript は書かない）
 * - ページの文字・/llms.txt・メタ情報・「AI で読む方へ」には、兎のことを書かない
 */

/** 絵のファイル（web/public/img）。背景は透明 */
export const USAGI_IMAGE = {
  large: { src: "/img/makkou-usagi-640.webp", width: 640, height: 325 },
} as const;

/** フッターの兎の、線だけの絵（640×325 の viewBox。線と内側の色・線の太さはファイルの中にある） */
export const USAGI_LINE_IMAGE = {
  src: "/img/makkou-usagi-line.svg",
  width: 64,
  height: 33,
} as const;

/**
 * 開会中の帯の兎の、線だけの絵（フッターと同じ線で、内側の塗りが無いもの）。
 * 帯には波の模様が無く、地の色がフッターと違うので、塗りを外してある。
 */
export const USAGI_LINE_CLEAR_IMAGE = {
  src: "/img/makkou-usagi-line-clear.svg",
  width: 56,
  height: 28,
} as const;

/** 帯の兎の幅（px）。傾きはフッターと同じ */
export const BAND_USAGI_WIDTH = 56;

/** フッターの兎の幅（px）と傾き（度、時計回り） */
export const FOOTER_USAGI_WIDTH = 64;
export const FOOTER_USAGI_ROTATE_DEG = 8;

/**
 * フッターの波間に漂う場所の候補（フッターの幅に対する、兎の真ん中の位置 %）。
 * 7か所。端の2つも、375px の幅で、傾けた兎（外枠の幅 約 68px）とフッターの端の間が 8px 以上あく位置。
 */
export const FOOTER_USAGI_SLOTS = [12, 25, 38, 50, 62, 75, 88] as const;

/** 日付が読めないときに出す、決まった1か所（真ん中） */
export const FOOTER_USAGI_FALLBACK_SLOT = 3;

export type JapanDate = { year: number; month: number; day: number };

/**
 * 最終更新日（日本時間の年月日。「AI で読む方へ」に出している日付と同じもの）から、
 * フッターの兎の場所（FOOTER_USAGI_SLOTS の番号）を選ぶ。
 * 同じ日付なら、いつでも同じ場所。日付が1日進むと、場所が1つ右へ（7日で1周）。
 * 日付が無い・読めないときは、決まった1か所。
 */
export function pickFooterUsagiSlot(date: JapanDate | null): number {
  if (date == null) return FOOTER_USAGI_FALLBACK_SLOT;
  const { year, month, day } = date;
  if (![year, month, day].every(Number.isInteger)) {
    return FOOTER_USAGI_FALLBACK_SLOT;
  }
  const days = Math.floor(Date.UTC(year, month - 1, day) / 86_400_000);
  if (Number.isNaN(days)) return FOOTER_USAGI_FALLBACK_SLOT;
  const n = FOOTER_USAGI_SLOTS.length;
  return ((days % n) + n) % n;
}

/** 検索の言葉で兎を出す言葉 */
export const USAGI_SEARCH_WORDS = [
  "うさぎ",
  "ウサギ",
  "兎",
  "真向兎",
  "真向き兎",
  "まむきうさぎ",
  "釘隠し",
  "陣屋",
] as const;

/** 比べる前にそろえる：全角と半角（NFKC）、カタカナをひらがなに */
export function normalizeForUsagi(text: string): string {
  return text
    .normalize("NFKC")
    .replace(/[ァ-ヶ]/g, (ch) => String.fromCharCode(ch.charCodeAt(0) - 0x60));
}

const NORMALIZED_USAGI_SEARCH_WORDS = USAGI_SEARCH_WORDS.map(normalizeForUsagi);

/** 検索の言葉に、兎を出す言葉のどれかが入っているか */
export function isUsagiQuery(query: string): boolean {
  if (!query) return false;
  const q = normalizeForUsagi(query);
  return NORMALIZED_USAGI_SEARCH_WORDS.some((word) => q.includes(word));
}

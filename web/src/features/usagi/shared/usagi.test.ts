import { describe, expect, it } from "vitest";
import {
  BAND_USAGI_WIDTH,
  FOOTER_USAGI_FALLBACK_SLOT,
  FOOTER_USAGI_ROTATE_DEG,
  FOOTER_USAGI_SLOTS,
  FOOTER_USAGI_WIDTH,
  isUsagiQuery,
  normalizeForUsagi,
  pickFooterUsagiSlot,
} from "./usagi";

describe("pickFooterUsagiSlot", () => {
  it("同じ日付なら、いつも同じ場所", () => {
    const date = { year: 2026, month: 12, day: 9 };
    expect(pickFooterUsagiSlot(date)).toBe(pickFooterUsagiSlot({ ...date }));
  });

  it("7日続けると、7か所を1回ずつ通る", () => {
    const slots = new Set<number>();
    for (let d = 1; d <= 7; d++) {
      slots.add(pickFooterUsagiSlot({ year: 2026, month: 12, day: d }));
    }
    expect(slots.size).toBe(FOOTER_USAGI_SLOTS.length);
  });

  it("1日進むと、場所が1つ進む（月や年をまたいでも）", () => {
    const pairs = [
      [
        { year: 2026, month: 12, day: 9 },
        { year: 2026, month: 12, day: 10 },
      ],
      [
        { year: 2026, month: 1, day: 31 },
        { year: 2026, month: 2, day: 1 },
      ],
      [
        { year: 2026, month: 12, day: 31 },
        { year: 2027, month: 1, day: 1 },
      ],
    ] as const;
    for (const [a, b] of pairs) {
      expect(pickFooterUsagiSlot(b)).toBe((pickFooterUsagiSlot(a) + 1) % 7);
    }
  });

  it("場所の番号は、いつも候補の範囲に入る", () => {
    for (let y = 2020; y <= 2030; y++) {
      for (let m = 1; m <= 12; m++) {
        const slot = pickFooterUsagiSlot({ year: y, month: m, day: 15 });
        expect(slot).toBeGreaterThanOrEqual(0);
        expect(slot).toBeLessThan(FOOTER_USAGI_SLOTS.length);
      }
    }
  });

  it("日付が無い・読めないときは、決まった1か所", () => {
    expect(pickFooterUsagiSlot(null)).toBe(FOOTER_USAGI_FALLBACK_SLOT);
    expect(pickFooterUsagiSlot({ year: Number.NaN, month: 1, day: 1 })).toBe(
      FOOTER_USAGI_FALLBACK_SLOT
    );
  });

  it("候補は7か所で、375px でも、傾けた兎の外枠とフッターの端の間が 8px 以上あく", () => {
    expect(FOOTER_USAGI_SLOTS).toHaveLength(7);
    const rad = (FOOTER_USAGI_ROTATE_DEG * Math.PI) / 180;
    const w = FOOTER_USAGI_WIDTH;
    const h = (w * 325) / 640;
    // 傾けた外枠の幅の半分
    const half = (w * Math.cos(rad) + h * Math.sin(rad)) / 2;
    for (const footerWidth of [375, 700]) {
      for (const pct of FOOTER_USAGI_SLOTS) {
        const center = (footerWidth * pct) / 100;
        expect(center - half).toBeGreaterThanOrEqual(8);
        expect(center + half).toBeLessThanOrEqual(footerWidth - 8);
      }
    }
  });

  it("候補は左から右へ順に並ぶ", () => {
    for (let i = 1; i < FOOTER_USAGI_SLOTS.length; i++) {
      const gap =
        ((FOOTER_USAGI_SLOTS[i] - FOOTER_USAGI_SLOTS[i - 1]) * 375) / 100;
      expect(gap).toBeGreaterThan(0);
    }
  });
});

describe("開会中の帯の兎", () => {
  it("傾けた外枠が、帯の右と下の端から 6px 以上あく（right-2 = 8px、bottom-2.5 = 10px）", () => {
    const rad = (FOOTER_USAGI_ROTATE_DEG * Math.PI) / 180;
    const w = BAND_USAGI_WIDTH;
    const h = (w * 325) / 640;
    const boxW = w * Math.cos(rad) + h * Math.sin(rad);
    const boxH = w * Math.sin(rad) + h * Math.cos(rad);
    // 回転は真ん中を軸にするので、外枠は、元の箱から左右に (boxW - w) / 2、上下に (boxH - h) / 2 はみ出す
    expect(8 - (boxW - w) / 2).toBeGreaterThanOrEqual(6);
    expect(10 - (boxH - h) / 2).toBeGreaterThanOrEqual(6);
  });
});

describe("isUsagiQuery", () => {
  it.each([
    "うさぎ",
    "ウサギ",
    "兎",
    "真向兎",
    "真向き兎",
    "まむきうさぎ",
    "釘隠し",
    "陣屋",
    "高山陣屋の釘隠し",
    "ｳｻｷﾞ",
    "ウサギ 観光",
    "マムキウサギ",
  ])("「%s」で出る", (q) => {
    expect(isUsagiQuery(q)).toBe(true);
  });

  it.each([
    "",
    "宿泊税",
    "ライチョウ",
    "陣",
    "うさ",
    "釘",
    "道路",
  ])("「%s」では出ない", (q) => {
    expect(isUsagiQuery(q)).toBe(false);
  });

  it("そろえ方：半角カナ・全角英数・カタカナ", () => {
    expect(normalizeForUsagi("ｳｻｷﾞ")).toBe("うさぎ");
    expect(normalizeForUsagi("ＡＢＣ１")).toBe("ABC1");
  });
});

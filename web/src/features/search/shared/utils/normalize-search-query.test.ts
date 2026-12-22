import { describe, expect, it } from "vitest";
import { buildSearchPatterns, normalizeDigits } from "./normalize-search-query";

describe("normalizeDigits", () => {
  it("全角の数字を半角に直す", () => {
    expect(normalizeDigits("議第７５号")).toBe("議第75号");
    expect(normalizeDigits("０１２３４５６７８９")).toBe("0123456789");
  });

  it("半角の数字と、数字以外の文字はそのまま", () => {
    expect(normalizeDigits("報第16号")).toBe("報第16号");
    expect(normalizeDigits("継続費")).toBe("継続費");
  });

  it("全角と半角が混ざっていても半角にそろえる", () => {
    expect(normalizeDigits("議第7５号")).toBe("議第75号");
  });
});

describe("buildSearchPatterns", () => {
  it("数字があれば、半角と全角の両方のパターンを返す（どちらで打っても同じ組）", () => {
    expect(buildSearchPatterns("議第７５号")).toEqual([
      "%議第７５号%",
      "%議第75号%",
    ]);
    expect(buildSearchPatterns("議第75号")).toEqual([
      "%議第75号%",
      "%議第７５号%",
    ]);
  });

  it("全角と半角が混ざっていれば、打ったまま・全部半角・全部全角の3つ", () => {
    expect(buildSearchPatterns("国道1５8号")).toEqual([
      "%国道1５8号%",
      "%国道158号%",
      "%国道１５８号%",
    ]);
  });

  it("数字が無ければ、パターンは1つ", () => {
    expect(buildSearchPatterns("継続費")).toEqual(["%継続費%"]);
  });

  it("実効文字が残らなければ空配列", () => {
    expect(buildSearchPatterns("   ")).toEqual([]);
    expect(buildSearchPatterns(',()"*')).toEqual([]);
  });
});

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
  it("数字を半角にそろえる前と後で違えば、両方のパターンを返す", () => {
    expect(buildSearchPatterns("議第７５号")).toEqual([
      "%議第７５号%",
      "%議第75号%",
    ]);
  });

  it("そろえても変わらなければ、パターンは1つ", () => {
    expect(buildSearchPatterns("継続費")).toEqual(["%継続費%"]);
    expect(buildSearchPatterns("請願第1号")).toEqual(["%請願第1号%"]);
  });

  it("実効文字が残らなければ空配列", () => {
    expect(buildSearchPatterns("   ")).toEqual([]);
    expect(buildSearchPatterns(',()"*')).toEqual([]);
  });
});

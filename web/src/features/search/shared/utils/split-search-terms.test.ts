import { describe, expect, it } from "vitest";
import { hasTooManySearchTerms, splitSearchTerms } from "./split-search-terms";

describe("splitSearchTerms", () => {
  it("空白の無い言葉は、1つのまま（中の記号も残す）", () => {
    expect(splitSearchTerms("子育て")).toEqual(["子育て"]);
    expect(splitSearchTerms("子育て（支援）")).toEqual(["子育て（支援）"]);
    expect(splitSearchTerms("子育て(支援)")).toEqual(["子育て(支援)"]);
  });

  it("半角・全角の空白で区切る（続いた空白・前後の空白は無いのと同じ）", () => {
    expect(splitSearchTerms("子育て 支援")).toEqual(["子育て", "支援"]);
    expect(splitSearchTerms("　子育て　 　支援 ")).toEqual(["子育て", "支援"]);
  });

  it("同じ言葉は1つにまとめ、記号だけの言葉は外す", () => {
    expect(splitSearchTerms("道路 除雪 道路")).toEqual(["道路", "除雪"]);
    expect(splitSearchTerms('道路 , () " 除雪')).toEqual(["道路", "除雪"]);
    expect(splitSearchTerms("　 ")).toEqual([]);
    expect(splitSearchTerms(',()"*')).toEqual([]);
  });

  it("数字の全角・半角だけが違う言葉は、同じ言葉とみて、先のものを残す", () => {
    expect(splitSearchTerms("令和７年度 道路 令和7年度")).toEqual([
      "令和７年度",
      "道路",
    ]);
  });

  it("6つ目からは使わない。数えるのは、まとめたあとの言葉", () => {
    expect(splitSearchTerms("a b c d e f")).toEqual(["a", "b", "c", "d", "e"]);
    expect(hasTooManySearchTerms("a b c d e f")).toBe(true);
    expect(hasTooManySearchTerms("a b c d e")).toBe(false);
    expect(hasTooManySearchTerms("a b c d e a ,")).toBe(false);
  });
});

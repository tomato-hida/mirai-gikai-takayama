import { describe, expect, it } from "vitest";
import type { BillSearchResult } from "../types/search-types";
import { mergeBillSearchResults } from "./merge-bill-search-results";

function bill(id: string, billNumber = ""): BillSearchResult {
  return {
    id,
    billNumber,
    title: `title-${id}`,
    summary: null,
    session: "令和8年第5回定例会（9月定例会）",
    publishedAt: null,
    tags: [],
  };
}

describe("mergeBillSearchResults", () => {
  it("委員会の審査で当たった議案（3つ目のリスト）も、重ねずに後ろへまとめる", () => {
    const contents = [bill("1", "議第19号")];
    const bills = [bill("2", "議第23号")];
    const reviews = [bill("2", "議第23号"), bill("3", "議第3号")];
    expect(
      mergeBillSearchResults([contents, bills, reviews], "倉田博之").map(
        (r) => r.id
      )
    ).toEqual(["1", "2", "3"]);
  });

  it("委員会の審査だけで当たった議案も、議案番号の完全一致なら先頭にする", () => {
    const reviews = [bill("3", "議第3号"), bill("4", "議第6号")];
    expect(
      mergeBillSearchResults([[], [], reviews], "議第6号").map((r) => r.id)
    ).toEqual(["4", "3"]);
  });

  it("同じ議案は1件にまとめ、最初に出てきたものを残す", () => {
    const a = [bill("1", "議第74号"), bill("2", "議第75号")];
    const b = [{ ...bill("2", "議第75号"), title: "別の見出し" }, bill("3")];
    const result = mergeBillSearchResults([a, b], "予算");
    expect(result.map((r) => r.id)).toEqual(["1", "2", "3"]);
    expect(result[1].title).toBe("title-2");
  });

  it("議案番号が検索語と完全に一致する議案を先頭にする", () => {
    const a = [bill("1", "議第74号"), bill("2", "議第75号")];
    const result = mergeBillSearchResults([a], "議第75号");
    expect(result.map((r) => r.id)).toEqual(["2", "1"]);
  });

  it("完全一致は、数字の全角・半角と前後の空白を区別しない", () => {
    const a = [bill("1", "議第7号"), bill("2", "議第75号")];
    expect(
      mergeBillSearchResults([a], " 議第７５号 ").map((r) => r.id)
    ).toEqual(["2", "1"]);
  });

  it("一部だけ一致する議案番号は先頭に動かさない", () => {
    const a = [bill("1", "議第70号"), bill("2", "議第75号")];
    expect(mergeBillSearchResults([a], "議第7").map((r) => r.id)).toEqual([
      "1",
      "2",
    ]);
  });

  it("議案番号が空の議案は、空の検索語とも一致扱いにしない", () => {
    const a = [bill("1", "議第1号"), bill("2", "")];
    expect(mergeBillSearchResults([a], "").map((r) => r.id)).toEqual([
      "1",
      "2",
    ]);
  });

  it("最大件数で切る", () => {
    const a = Array.from({ length: 5 }, (_, i) => bill(String(i)));
    expect(mergeBillSearchResults([a], "x", 3)).toHaveLength(3);
  });
});

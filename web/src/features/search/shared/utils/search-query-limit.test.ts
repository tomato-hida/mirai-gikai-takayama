import { describe, expect, it } from "vitest";
import {
  isSearchQueryTooLong,
  MAX_SEARCH_QUERY_LENGTH,
  SEARCH_QUERY_TOO_LONG_MESSAGE,
} from "./search-query-limit";

describe("isSearchQueryTooLong", () => {
  it("上限は100文字", () => {
    expect(MAX_SEARCH_QUERY_LENGTH).toBe(100);
  });

  it("100文字ちょうどは検索する", () => {
    expect(isSearchQueryTooLong("あ".repeat(100))).toBe(false);
  });

  it("101文字は検索しない", () => {
    expect(isSearchQueryTooLong("あ".repeat(101))).toBe(true);
  });

  it("サロゲートペアの字も1字と数える", () => {
    expect(isSearchQueryTooLong("𠮷".repeat(100))).toBe(false);
    expect(isSearchQueryTooLong("𠮷".repeat(101))).toBe(true);
  });

  it("案内の文", () => {
    expect(SEARCH_QUERY_TOO_LONG_MESSAGE).toBe(
      "検索の言葉は100文字までにしてください。"
    );
  });
});

// @vitest-environment jsdom
import { cleanup, render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it } from "vitest";
import type { SearchResults } from "../../shared/types/search-types";
import { SearchResultTabs } from "./search-result-tabs";

function results(
  billTotal: number,
  billItems: number,
  questionTotal = 0
): SearchResults {
  return {
    bills: {
      total: billTotal,
      items: Array.from({ length: billItems }, (_, i) => ({
        id: `b${i}`,
        billNumber: `議第${i + 1}号`,
        title: `見出し${i}`,
        summary: null,
        session: "会期",
        publishedAt: null,
        tags: [],
      })),
    },
    questions: {
      total: questionTotal,
      items: Array.from({ length: questionTotal }, (_, i) => ({
        id: `q${i}`,
        questioner: "議員",
        topics: [],
        summary: null,
        session: "会期",
      })),
    },
    committees: { total: 0, items: [] },
  };
}

const text = () => document.body.textContent ?? "";

describe("SearchResultTabs の件数", () => {
  afterEach(cleanup);

  it("50件を超えて当たったら、当たった件数と出している件数を書く", () => {
    render(<SearchResultTabs query="子育て" results={results(137, 50, 2)} />);
    expect(text()).toContain("「子育て」の検索結果 全139件");
    expect(screen.getByRole("button", { name: "すべて139" })).toBeTruthy();
    expect(screen.getByRole("button", { name: "議案137" })).toBeTruthy();
    expect(text()).toContain("137件のうち50件");
    expect(text()).toContain(
      "137件当たりました。ここに出しているのは50件です。空白で区切って言葉を足すと絞れます。"
    );
  });

  it("出している50件のリンクが、押さなくても全部 HTML に入っている（残りは畳んだ details の中）", () => {
    render(<SearchResultTabs query="子育て" results={results(137, 50)} />);
    const hrefs = [...document.querySelectorAll("a")].map((a) =>
      a.getAttribute("href")
    );
    expect(hrefs).toEqual(Array.from({ length: 50 }, (_, i) => `/bills/b${i}`));

    const details = document.querySelector("details");
    const inside = details?.querySelectorAll("a").length ?? 0;
    expect(details?.open).toBe(false);
    expect(inside).toBeGreaterThan(0);
    expect(details?.querySelector("summary")?.textContent).toBe(
      `残り${inside}件を表示`
    );
  });

  it("はじめに出す数までなら、畳む所は無い", () => {
    render(<SearchResultTabs query="子育て" results={results(3, 3)} />);
    expect(document.querySelectorAll("a")).toHaveLength(3);
    expect(document.querySelector("details")).toBeNull();
  });

  it("50件ちょうどなら、足す行は出さない", () => {
    render(<SearchResultTabs query="子育て" results={results(50, 50)} />);
    expect(text()).toContain("全50件");
    expect(text()).not.toContain("のうち");
    expect(text()).not.toContain("当たりました");
  });

  it("言葉が6つ以上のときだけ、5つまでで探していることを書く（0件のときも）", () => {
    const notice = "言葉は5つまでで探しています。";
    render(<SearchResultTabs query="a b c d e" results={results(1, 1)} />);
    expect(text()).not.toContain(notice);
    cleanup();
    render(<SearchResultTabs query="a b c d e f" results={results(1, 1)} />);
    expect(text()).toContain(notice);
    cleanup();
    render(<SearchResultTabs query="a b c d e f" results={results(0, 0)} />);
    expect(text()).toContain(notice);
    expect(text()).toContain("一致する結果はありませんでした");
  });
});

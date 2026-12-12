import { describe, expect, it } from "vitest";
import { formatQuestionDate } from "./format-question-date";

describe("formatQuestionDate", () => {
  it("YYYY-MM-DD を「YYYY年M月D日」にする（月と日の先頭の0は外す）", () => {
    expect(formatQuestionDate("2026-09-15")).toBe("2026年9月15日");
    expect(formatQuestionDate("2026-12-01")).toBe("2026年12月1日");
  });

  it("空・null・undefined は null", () => {
    expect(formatQuestionDate("")).toBeNull();
    expect(formatQuestionDate(null)).toBeNull();
    expect(formatQuestionDate(undefined)).toBeNull();
  });

  it("形が違うものは null", () => {
    expect(formatQuestionDate("2026/09/15")).toBeNull();
    expect(formatQuestionDate("2026-09-15T00:00:00")).toBeNull();
  });
});

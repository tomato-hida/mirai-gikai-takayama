import { describe, expect, it } from "vitest";
import { shouldShowInterviewEntry } from "./interview-entry";

describe("shouldShowInterviewEntry", () => {
  it("機能が無効なら、インタビュー設定があっても出さない", () => {
    expect(shouldShowInterviewEntry(false, true)).toBe(false);
  });

  it("機能が有効で、インタビュー設定があるときだけ出す", () => {
    expect(shouldShowInterviewEntry(true, true)).toBe(true);
  });

  it("機能が有効でも、インタビュー設定が無ければ出さない", () => {
    expect(shouldShowInterviewEntry(true, false)).toBe(false);
    expect(shouldShowInterviewEntry(true, undefined)).toBe(false);
    expect(shouldShowInterviewEntry(true, null)).toBe(false);
  });
});

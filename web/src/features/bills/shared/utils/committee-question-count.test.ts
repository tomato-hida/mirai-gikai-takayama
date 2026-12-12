import { describe, expect, it } from "vitest";
import {
  committeeQuestionBadgeLabel,
  committeeQuestionCountField,
} from "./committee-question-count";

describe("committeeQuestionCountField", () => {
  const counts = new Map([
    ["a", 16],
    ["b", 0],
  ]);
  it("委員会の審査がある議案にだけ数を付ける（0問も付ける）", () => {
    expect(committeeQuestionCountField("a", counts)).toEqual({
      committeeQuestionCount: 16,
    });
    expect(committeeQuestionCountField("b", counts)).toEqual({
      committeeQuestionCount: 0,
    });
  });
  it("無い議案には項目そのものを付けない", () => {
    expect(committeeQuestionCountField("z", counts)).toEqual({});
    expect(
      "committeeQuestionCount" in committeeQuestionCountField("z", counts)
    ).toBe(false);
  });
});

describe("committeeQuestionBadgeLabel", () => {
  it("札の言葉", () => {
    expect(committeeQuestionBadgeLabel(16)).toBe("委員会の質疑 16問");
    expect(committeeQuestionBadgeLabel(0)).toBe("委員会の質疑 0問");
  });
});

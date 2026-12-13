import { describe, expect, it } from "vitest";
import { buildAiPasteText } from "./ai-paste-text";

describe("buildAiPasteText", () => {
  it("2行の文を、サイト名と末尾の / を外した URL で作る", () => {
    expect(buildAiPasteText("みらい議会＠高山市", "https://example.jp/")).toBe(
      "みらい議会＠高山市（https://example.jp）を見てください。\n最初に https://example.jp/for-ai-readers を読んでから、質問に答えてください。"
    );
  });
});

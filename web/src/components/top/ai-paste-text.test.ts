import { describe, expect, it } from "vitest";
import { AI_PASTE_HEADING, buildAiPasteText } from "./ai-paste-text";

describe("buildAiPasteText", () => {
  it("3行の文を、サイト名と末尾の / を外した URL で作る", () => {
    expect(buildAiPasteText("みらい議会＠高山市", "https://example.jp/")).toBe(
      "みらい議会＠高山市（https://example.jp）を見てください。\n最初に、次のページを読んでから質問に答えてください。\nhttps://example.jp/for-ai-readers"
    );
  });
});

describe("AI_PASTE_HEADING", () => {
  it("見出しの文言", () => {
    expect(AI_PASTE_HEADING).toBe(
      "ご自身の AI に貼る文（押すとコピーされます）"
    );
  });
});

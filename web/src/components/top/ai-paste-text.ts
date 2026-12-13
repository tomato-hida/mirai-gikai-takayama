/**
 * 高山市版: ホームの「AI に貼る文」（2026-12-13）。文言は指示のまま。変えない。
 * サイトの URL は env.webUrl（末尾の / なし）、サイト名は siteConfig.siteName。
 */
export const AI_PASTE_HEADING = "AI に貼る文（押すとコピーされます）";
export const AI_PASTE_BUTTON_LABEL = "この文をコピー";
export const AI_PASTE_COPIED_LABEL = "コピーしました";
export const AI_PASTE_FAILED_LABEL =
  "コピーできませんでした。上の文を選んで写してください";

/** 箱の中に見える文（2行）。これがそのままコピーされる */
export function buildAiPasteText(siteName: string, webUrl: string): string {
  const url = webUrl.replace(/\/+$/, "");
  return [
    `${siteName}（${url}）を見てください。`,
    `最初に ${url}/for-ai-readers を読んでから、質問に答えてください。`,
  ].join("\n");
}

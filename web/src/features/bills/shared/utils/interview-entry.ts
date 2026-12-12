/**
 * 高山市版: 議案の一覧・詳細に「AIインタビュー」への入口（札・ボタン）を出すか。
 *
 * DB にインタビュー設定があっても、`siteConfig.features.aiInterview` が false なら出さない。
 * （管理画面で設定を作っただけで、切ってある機能の入口が画面に出ないようにする）
 */
export function shouldShowInterviewEntry(
  aiInterviewEnabled: boolean,
  hasInterview: boolean | null | undefined
): boolean {
  return aiInterviewEnabled && hasInterview === true;
}

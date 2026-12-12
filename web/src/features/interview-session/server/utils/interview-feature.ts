import "server-only";

import { siteConfig } from "@/config/site.config";

/**
 * 高山市版: AI インタビュー（とそれにつながる報告・有識者登録・リアクション）を切ってあるかを、
 * Server Action の頭で確かめる（2026-12-09）。
 * Server Action は画面から出していなくても直に呼べるので、切ってあるときは何もせずに断る。
 */
export const INTERVIEW_FEATURE_DISABLED_ERROR =
  "この機能は現在ご利用いただけません";

export function isInterviewFeatureEnabled(): boolean {
  return siteConfig.features.aiInterview;
}

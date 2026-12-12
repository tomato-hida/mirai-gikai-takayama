"use server";

import {
  INTERVIEW_FEATURE_DISABLED_ERROR,
  isInterviewFeatureEnabled,
} from "@/features/interview-session/server/utils/interview-feature";
import { verifySessionOwnership } from "@/features/interview-session/server/utils/verify-session-ownership";
import {
  findReportBySessionId,
  updateReportPublicSetting,
} from "../repositories/interview-report-repository";

interface UpdatePublicSettingResult {
  success: boolean;
  error?: string;
}

/**
 * インタビューレポートの公開設定を更新する
 */
export async function updatePublicSetting(
  sessionId: string,
  isPublic: boolean
): Promise<UpdatePublicSettingResult> {
  // 高山市版: 機能を切ってあるときは何もせずに断る
  if (!isInterviewFeatureEnabled()) {
    return { success: false, error: INTERVIEW_FEATURE_DISABLED_ERROR };
  }
  const ownershipResult = await verifySessionOwnership(sessionId);

  if (!ownershipResult.authorized) {
    return { success: false, error: ownershipResult.error };
  }

  try {
    const report = await findReportBySessionId(sessionId);
    await updateReportPublicSetting(report.id, isPublic);
    return { success: true };
  } catch {
    return { success: false, error: "公開設定の更新に失敗しました" };
  }
}

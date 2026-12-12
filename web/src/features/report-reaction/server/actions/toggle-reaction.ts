"use server";

import {
  INTERVIEW_FEATURE_DISABLED_ERROR,
  isInterviewFeatureEnabled,
} from "@/features/interview-session/server/utils/interview-feature";
import { getAuthenticatedUser } from "@/features/interview-session/server/utils/verify-session-ownership";
import type { ReactionType } from "../../shared/types";
import {
  deleteReaction,
  findUserReaction,
  getReportPublicStatus,
  upsertReaction,
} from "../repositories/report-reaction-repository";

interface ToggleReactionResult {
  success: boolean;
  error?: string;
  /** トグル後のユーザーのリアクション状態（nullは解除） */
  newReaction: ReactionType | null;
}

/**
 * リアクションをトグルする
 * - 同じリアクションをクリック → 解除（削除）
 * - 別のリアクションをクリック → 切り替え（更新）
 * - リアクションなし → 追加（挿入）
 */
export async function toggleReaction(
  reportId: string,
  reactionType: ReactionType
): Promise<ToggleReactionResult> {
  // 高山市版: 機能を切ってあるときは何もせずに断る
  if (!isInterviewFeatureEnabled()) {
    return {
      success: false,
      error: INTERVIEW_FEATURE_DISABLED_ERROR,
      newReaction: null,
    };
  }
  const authResult = await getAuthenticatedUser();
  if (!authResult.authenticated) {
    return {
      success: false,
      error: "認証が必要です",
      newReaction: null,
    };
  }

  const userId = authResult.userId;

  try {
    const isPublic = await getReportPublicStatus(reportId);
    if (!isPublic) {
      return {
        success: false,
        error: "公開されていないレポートにはリアクションできません",
        newReaction: null,
      };
    }

    const currentReaction = await findUserReaction(reportId, userId);

    if (currentReaction === reactionType) {
      await deleteReaction(reportId, userId);
      return { success: true, newReaction: null };
    }

    await upsertReaction(reportId, userId, reactionType);
    return { success: true, newReaction: reactionType };
  } catch {
    return {
      success: false,
      error: "リアクションの更新に失敗しました",
      newReaction: null,
    };
  }
}

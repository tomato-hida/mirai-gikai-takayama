"use server";

import type { InterviewSession } from "../../shared/types";
import { createInterviewSessionCore } from "../services/create-interview-session-core";
import {
  INTERVIEW_FEATURE_DISABLED_ERROR,
  isInterviewFeatureEnabled,
} from "../utils/interview-feature";

export async function createInterviewSession({
  interviewConfigId,
}: {
  interviewConfigId: string;
}): Promise<InterviewSession> {
  // 高山市版: 機能を切ってあるときは何もせずに断る（もとから失敗は例外で返す）
  if (!isInterviewFeatureEnabled()) {
    throw new Error(INTERVIEW_FEATURE_DISABLED_ERROR);
  }
  return createInterviewSessionCore({ interviewConfigId });
}

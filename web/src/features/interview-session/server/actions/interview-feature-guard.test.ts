/**
 * 高山市版: AI インタビューを切ってあるとき（site.config の features.aiInterview が false）、
 * インタビュー・報告・有識者登録・リアクションの Server Action は、認証も DB も触らずに断る。
 */
import { beforeEach, describe, expect, it, vi } from "vitest";

vi.mock("server-only", () => ({}));

// DB・認証に触る関数は、すべて呼ばれたら分かるようにしておく
const { touched, spy } = vi.hoisted(() => {
  const touched = vi.fn();
  const spy =
    (name: string) =>
    (...args: unknown[]) => {
      touched(name, ...args);
      throw new Error(`呼ばれてはいけない: ${name}`);
    };
  return { touched, spy };
});

vi.mock("../utils/verify-session-ownership", () => ({
  verifySessionOwnership: spy("verifySessionOwnership"),
  getAuthenticatedUser: spy("getAuthenticatedUser"),
}));
vi.mock("../repositories/interview-session-repository", () => ({
  updateInterviewSessionArchived: spy("updateInterviewSessionArchived"),
  updateInterviewSessionRating: spy("updateInterviewSessionRating"),
  findSessionRatingById: spy("findSessionRatingById"),
  insertInterviewRatingFeedbacks: spy("insertInterviewRatingFeedbacks"),
}));
vi.mock("../services/create-interview-session-core", () => ({
  createInterviewSessionCore: spy("createInterviewSessionCore"),
}));
vi.mock(
  "@/features/interview-report/server/repositories/expert-registration-repository",
  () => ({
    createExpertRegistration: spy("createExpertRegistration"),
    findExpertRegistrationByEmail: spy("findExpertRegistrationByEmail"),
    findExpertRegistrationByUserId: spy("findExpertRegistrationByUserId"),
  })
);
vi.mock(
  "@/features/interview-report/server/repositories/interview-report-repository",
  () => ({
    findReportBySessionId: spy("findReportBySessionId"),
    updateReportPublicSetting: spy("updateReportPublicSetting"),
  })
);
vi.mock(
  "@/features/interview-report/server/loaders/get-all-public-reports-by-bill-id",
  () => ({
    getPublicReportsByBillIdPaginated: spy("getPublicReportsByBillIdPaginated"),
  })
);
vi.mock(
  "@/features/report-reaction/server/loaders/get-report-reactions",
  () => ({ getReportReactionsBatch: spy("getReportReactionsBatch") })
);
vi.mock(
  "@/features/report-reaction/server/repositories/report-reaction-repository",
  () => ({
    deleteReaction: spy("deleteReaction"),
    findUserReaction: spy("findUserReaction"),
    getReportPublicStatus: spy("getReportPublicStatus"),
    upsertReaction: spy("upsertReaction"),
  })
);

import { siteConfig } from "@/config/site.config";
import { fetchMorePublicReports } from "@/features/interview-report/server/actions/fetch-more-public-reports";
import { registerExpert } from "@/features/interview-report/server/actions/register-expert";
import { updatePublicSetting } from "@/features/interview-report/server/actions/update-public-setting";
import { toggleReaction } from "@/features/report-reaction/server/actions/toggle-reaction";
import { INTERVIEW_FEATURE_DISABLED_ERROR } from "../utils/interview-feature";
import { archiveInterviewSession } from "./archive-interview-session";
import { createInterviewSession } from "./create-interview-session";
import { submitInterviewFeedback } from "./submit-interview-feedback";
import { submitInterviewRating } from "./submit-interview-rating";

const SESSION_ID = "00000000-0000-4000-8000-000000000001";
const DISABLED = { success: false, error: INTERVIEW_FEATURE_DISABLED_ERROR };

describe("AI インタビューを切ってあるときの Server Action", () => {
  beforeEach(() => touched.mockClear());

  it("高山市版の既定は切ってある", () => {
    expect(siteConfig.features.aiInterview).toBe(false);
  });

  it("インタビューの作成は例外で断る", async () => {
    await expect(
      createInterviewSession({ interviewConfigId: SESSION_ID })
    ).rejects.toThrow(INTERVIEW_FEATURE_DISABLED_ERROR);
  });

  it("アーカイブ・星の評価・低評価のタグは断る", async () => {
    expect(await archiveInterviewSession(SESSION_ID)).toEqual(DISABLED);
    expect(await submitInterviewRating(SESSION_ID, 5)).toEqual(DISABLED);
    expect(
      await submitInterviewFeedback(SESSION_ID, ["other"] as never)
    ).toEqual(DISABLED);
  });

  it("報告の公開設定・有識者登録は断る", async () => {
    expect(await updatePublicSetting(SESSION_ID, true)).toEqual(DISABLED);
    expect(
      await registerExpert({
        name: "試し",
        affiliation: "試し",
        email: "test@example.com",
        privacyAgreed: true,
      })
    ).toEqual(DISABLED);
  });

  it("リアクションは断る", async () => {
    expect(await toggleReaction(SESSION_ID, "helpful" as never)).toEqual({
      ...DISABLED,
      newReaction: null,
    });
  });

  it("報告の続きの読み込みは空を返す", async () => {
    expect(await fetchMorePublicReports(SESSION_ID, 0)).toEqual({
      reports: [],
      reactionsRecord: {},
      hasMore: false,
    });
  });

  it("どの Action も、認証と DB の関数を1つも呼ばない", async () => {
    await createInterviewSession({ interviewConfigId: SESSION_ID }).catch(
      () => {}
    );
    await archiveInterviewSession(SESSION_ID);
    await submitInterviewRating(SESSION_ID, 5);
    await submitInterviewFeedback(SESSION_ID, ["other"] as never);
    await updatePublicSetting(SESSION_ID, true);
    await registerExpert({
      name: "試し",
      affiliation: "試し",
      email: "test@example.com",
      privacyAgreed: true,
    });
    await toggleReaction(SESSION_ID, "helpful" as never);
    await fetchMorePublicReports(SESSION_ID, 0);
    expect(touched).not.toHaveBeenCalled();
  });
});

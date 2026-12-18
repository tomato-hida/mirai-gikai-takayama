import "server-only";

import { siteConfig } from "@/config/site.config";
import { getCommitteeReviewListBySession } from "@/features/bill-committee-review/server/loaders/get-committee-review-list-by-session";
import {
  aboutBillsSessionCounts,
  afterVoteBillNumbers,
  petitionSessionCounts,
  proposalSessionCounts,
  totalCommitteeReviewCounts,
} from "@/features/bill-committee-review/shared/utils/build-committee-review-list";
import { getGeneralQuestionsBySession } from "@/features/general-questions/server/loaders/get-general-questions-by-session";
import { env } from "@/lib/env";
import type {
  AiReadersDynamic,
  AiReadersSessionEntrance,
} from "../../shared/ai-readers-content";
import { latestJapanDate } from "../../shared/latest-japan-date";
import {
  countCommitteeReviews,
  countPublishedBillsBySession,
  findCouncilSessionNamesOldestFirst,
  findCouncilSessionsNewestFirst,
  findLatestUpdatedAts,
} from "../repositories/ai-readers-repository";

/**
 * 会期ごとの入口の数。会期ごとのページと同じ読み方で数える
 * （一般質問と委員会の審査は、ページと同じ loader を使う）
 */
async function loadSessionEntrances(): Promise<AiReadersSessionEntrance[]> {
  const sessions = await findCouncilSessionsNewestFirst();
  return Promise.all(
    sessions.map(async (s) => {
      const [billCount, questions, reviewRecords] = await Promise.all([
        siteConfig.features.bills ? countPublishedBillsBySession(s.id) : 0,
        siteConfig.features.generalQuestions
          ? getGeneralQuestionsBySession(s.id)
          : [],
        siteConfig.features.bills ? getCommitteeReviewListBySession(s.id) : [],
      ]);
      const review = totalCommitteeReviewCounts(reviewRecords);
      return {
        name: s.name,
        slug: s.slug,
        billCount,
        questionerCount: new Set(questions.map((q) => q.questioner_name)).size,
        committeeReviewBillCount: review.billCount,
        committeeReviewExchangeCount: review.exchangeTotal,
        committeeReviewZeroQuestionBillCount: review.zeroQuestionBillCount,
        committeeReviewPointCount: review.pointTotal,
        committeeReviewMissingPointCount: review.missingPointTotal,
        committeeReviewNoRontenBillCount: review.noRontenBillCount,
        // どの議案についての問いかの札がある一括審査（令和5年12月の指定管理者の2つ）がある会期だけ。ほかは null
        committeeReviewAboutBills: aboutBillsSessionCounts(reviewRecords),
        // 討議をするかを起立で決めた議案（令和5年9月の議第83号・認第1号・認第5号から）がある会期だけ。ほかは null
        committeeReviewProposal: proposalSessionCounts(reviewRecords),
        // 採決のあとの協議がある議案（令和6年3月の議第39号・令和5年9月の議第103号）の番号。無い会期は空
        committeeReviewAfterVoteBills: afterVoteBillNumbers(reviewRecords),
        // 請願の審査（令和5年6月の請願第1号）がある会期だけ。ほかは null
        committeeReviewPetition: petitionSessionCounts(reviewRecords),
      };
    })
  );
}

/** 「AI で読む方へ」に差し込む会期名・最終更新日・委員会の審査の数・会期ごとの入口を DB から読む */
export async function loadAiReadersData(): Promise<AiReadersDynamic> {
  const [sessionNames, updatedAts, committeeReviewCount, sessionEntrances] =
    await Promise.all([
      findCouncilSessionNamesOldestFirst(),
      findLatestUpdatedAts(),
      countCommitteeReviews(),
      loadSessionEntrances(),
    ]);
  return {
    sessionNames,
    lastUpdated: latestJapanDate(updatedAts),
    committeeReviewCount,
    webUrl: env.webUrl,
    sessionEntrances,
  };
}

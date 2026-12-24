import "server-only";

import { unstable_cache } from "next/cache";
import { siteConfig } from "@/config/site.config";
import { findCommitteeReviewListBySession } from "@/features/bill-committee-review/server/repositories/bill-committee-review-repository";
import {
  aboutBillsSessionCounts,
  afterVoteBillNumbers,
  petitionSessionCounts,
  proposalSessionCounts,
  totalCommitteeReviewCounts,
} from "@/features/bill-committee-review/shared/utils/build-committee-review-list";
import { findPublishedGeneralQuestionsBySession } from "@/features/general-questions/server/repositories/general-questions-repository";
import { countQuestionsByMember } from "@/features/members/server/repositories/members-repository";
import { buildMemberListRows } from "@/features/members/shared/members";
import { membersData } from "@/features/members/shared/members-data.generated";
import { CACHE_TAGS, DATA_CACHE_REVALIDATE_SECONDS } from "@/lib/cache-tags";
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
 * （一般質問と委員会の審査は、ページの loader と同じ repositories の読み取り）。
 * 高山市版（2026-12-19。運用 第3段階）：ページの loader（unstable_cache）を通さない。通すと、会期ごとの一般質問と
 * 審査の一覧（1会期で数百KB）が、/llms.txt と「AI で読む方へ」で別の鍵として2回ずつ覚えられていた
 * （route と page は別の束にまとまり、unstable_cache の鍵に入る関数の字が違うため）。
 * 数えた結果だけを、下の loadAiReadersData で1つにまとめて覚える。
 */
async function loadSessionEntrances(): Promise<AiReadersSessionEntrance[]> {
  const sessions = await findCouncilSessionsNewestFirst();
  return Promise.all(
    sessions.map(async (s) => {
      const [billCount, questions, reviewRecords] = await Promise.all([
        siteConfig.features.bills ? countPublishedBillsBySession(s.id) : 0,
        siteConfig.features.generalQuestions
          ? findPublishedGeneralQuestionsBySession(s.id)
          : [],
        siteConfig.features.bills ? findCommitteeReviewListBySession(s.id) : [],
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

/**
 * 「AI で読む方へ」に差し込む会期名・最終更新日・委員会の審査の数・会期ごとの入口を DB から読む。
 * 高山市版（2026-12-19。運用 第3段階）：結果（数KB）を1つにまとめて覚える。データを入れ直したあとの revalidate で消える
 */
export const loadAiReadersData = unstable_cache(
  readAiReadersData,
  // 高山市版: 議員ごとの入口を足して形が変わったので v2（2026-12-19、議員 第1段階）
  ["ai-readers-data-v3"],
  {
    revalidate: DATA_CACHE_REVALIDATE_SECONDS,
    tags: [
      CACHE_TAGS.BILLS,
      CACHE_TAGS.COUNCIL_SESSIONS,
      CACHE_TAGS.GENERAL_QUESTIONS,
    ],
  }
);

async function readAiReadersData(): Promise<AiReadersDynamic> {
  const [
    sessionNames,
    updatedAts,
    committeeReviewCount,
    sessionEntrances,
    questionCounts,
  ] = await Promise.all([
    findCouncilSessionNamesOldestFirst(),
    findLatestUpdatedAts(),
    countCommitteeReviews(),
    loadSessionEntrances(),
    countQuestionsByMember(),
  ]);
  // 議員ごとの入口：議員の一覧のページと同じ数え方（DB にある会期の分だけ）
  const memberEntrances = buildMemberListRows(
    membersData,
    new Set(sessionEntrances.map((e) => e.slug)),
    new Map(Object.entries(questionCounts))
  ).map((r) => ({
    seat: r.seat,
    name: r.name,
    resignedOn: r.resignedOn,
    questionCount: r.questionCount,
    reviewBillCount: r.reviewBillCount,
  }));
  return {
    sessionNames,
    lastUpdated: latestJapanDate(updatedAts),
    committeeReviewCount,
    webUrl: env.webUrl,
    sessionEntrances,
    memberEntrances,
  };
}

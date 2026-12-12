import "server-only";

import type { AiReadersDynamic } from "../../shared/ai-readers-content";
import { latestJapanDate } from "../../shared/latest-japan-date";
import {
  countCommitteeReviews,
  findCouncilSessionNamesOldestFirst,
  findLatestUpdatedAts,
} from "../repositories/ai-readers-repository";

/** 「AI で読む方へ」に差し込む会期名・最終更新日・委員会の審査の数を DB から読む */
export async function loadAiReadersData(): Promise<AiReadersDynamic> {
  const [sessionNames, updatedAts, committeeReviewCount] = await Promise.all([
    findCouncilSessionNamesOldestFirst(),
    findLatestUpdatedAts(),
    countCommitteeReviews(),
  ]);
  return {
    sessionNames,
    lastUpdated: latestJapanDate(updatedAts),
    committeeReviewCount,
  };
}

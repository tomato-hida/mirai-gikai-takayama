import "server-only";
import { unstable_cache } from "next/cache";
import { CACHE_TAGS } from "@/lib/cache-tags";
import { findSessionIdsWithCommitteeReviews } from "../repositories/bill-committee-review-repository";

/** 高山市版: 委員会の審査が1件以上ある会期の id（ヘッダーのメニューと2段目に使う） */
export async function getSessionIdsWithCommitteeReviews(): Promise<string[]> {
  return _getCached();
}

const _getCached = unstable_cache(
  async (): Promise<string[]> => findSessionIdsWithCommitteeReviews(),
  ["session-ids-with-committee-reviews"],
  {
    revalidate: 600,
    tags: [CACHE_TAGS.BILLS, CACHE_TAGS.COUNCIL_SESSIONS],
  }
);

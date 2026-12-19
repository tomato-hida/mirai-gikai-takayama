import "server-only";
import { unstable_cache } from "next/cache";
import { CACHE_TAGS, DATA_CACHE_REVALIDATE_SECONDS } from "@/lib/cache-tags";
import type { CommitteeReviewListRecord } from "../../shared/types";
import { findCommitteeReviewListBySession } from "../repositories/bill-committee-review-repository";

/**
 * 高山市版: 会期の委員会の審査の一覧。見出しはいつもやさしい版なので、版はキャッシュの鍵に入れない。
 * 議案と同じキャッシュの札（bills）で消える。
 */
export const getCommitteeReviewListBySession = unstable_cache(
  async (councilSessionId: string): Promise<CommitteeReviewListRecord[]> =>
    findCommitteeReviewListBySession(councilSessionId),
  ["committee-review-list-by-session"],
  {
    revalidate: DATA_CACHE_REVALIDATE_SECONDS,
    tags: [CACHE_TAGS.BILLS],
  }
);

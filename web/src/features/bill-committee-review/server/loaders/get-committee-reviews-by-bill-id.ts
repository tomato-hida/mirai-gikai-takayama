import { unstable_cache } from "next/cache";
import { CACHE_TAGS, DATA_CACHE_REVALIDATE_SECONDS } from "@/lib/cache-tags";
import type { CommitteeReviewRecord } from "../../shared/types";
import { findCommitteeReviewsByBillId } from "../repositories/bill-committee-review-repository";

/**
 * 高山市版: 議案の委員会の審査。やさしい版・くわしい版に関係なく、議案の id だけで引く。
 * 議案と同じキャッシュの札（bills）で消える。
 */
export const getCommitteeReviewsByBillId = unstable_cache(
  async (billId: string): Promise<CommitteeReviewRecord[]> =>
    findCommitteeReviewsByBillId(billId),
  ["committee-reviews-by-bill-id"],
  {
    revalidate: DATA_CACHE_REVALIDATE_SECONDS,
    tags: [CACHE_TAGS.BILLS],
  }
);

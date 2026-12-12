import { unstable_cache } from "next/cache";
import { findCommitteeExchangeCountsByBillIds } from "@/features/bill-committee-review/server/repositories/bill-committee-review-repository";
import { committeeQuestionCountField } from "../../shared/utils/committee-question-count";
import { getDifficultyLevel } from "@/features/bill-difficulty/server/loaders/get-difficulty-level";
import type { DifficultyLevelEnum } from "@/features/bill-difficulty/shared/types";
import { CACHE_TAGS } from "@/lib/cache-tags";
import type { BillWithContent } from "../../shared/types";
import {
  findPublishedBillsWithContents,
  findTagsByBillIds,
  findBillIdsWithPublicInterview,
} from "../repositories/bill-repository";

export async function getBills(): Promise<BillWithContent[]> {
  // キャッシュ外でcookiesにアクセス
  const difficultyLevel = await getDifficultyLevel();
  return _getCachedBills(difficultyLevel);
}

const _getCachedBills = unstable_cache(
  async (difficultyLevel: DifficultyLevelEnum): Promise<BillWithContent[]> => {
    const data = await findPublishedBillsWithContents(difficultyLevel);

    // タグ情報とインタビュー状態を一括取得
    const billIds = data.map((item) => item.id);
    const [tagsByBillId, interviewBillIds, committeeCounts] = await Promise.all(
      [
        findTagsByBillIds(billIds),
        findBillIdsWithPublicInterview(billIds),
        findCommitteeExchangeCountsByBillIds(billIds),
      ]
    );

    const billsWithContent: BillWithContent[] = data.map((item) => {
      const { bill_contents, ...bill } = item;
      return {
        ...bill,
        bill_content: Array.isArray(bill_contents)
          ? bill_contents[0]
          : undefined,
        tags: tagsByBillId.get(item.id) ?? [],
        hasPublicInterview: interviewBillIds.has(item.id),
        ...committeeQuestionCountField(item.id, committeeCounts),
      };
    });

    return billsWithContent;
  },
  ["bills-list"],
  {
    revalidate: 600, // 10分（600秒）
    tags: [CACHE_TAGS.BILLS, CACHE_TAGS.INTERVIEW_CONFIGS],
  }
);

import "server-only";
import { unstable_cache } from "next/cache";
import { CACHE_TAGS, DATA_CACHE_REVALIDATE_SECONDS } from "@/lib/cache-tags";
import { membersData } from "../../shared/members-data.generated";
import { reviewBillIds } from "../../shared/members";
import type { MemberBillRow, MemberQuestionRow } from "../../shared/types";
import {
  findMemberQuestions,
  findPublishedBillsByIds,
} from "../repositories/members-repository";

export type MemberPageRows = {
  questions: MemberQuestionRow[];
  bills: MemberBillRow[];
};

/**
 * 高山市版: 議員のページの DB の読み取り（その議員の一般質問の軽い列と、索引の議案の名前）を、氏名ごとに1つ覚える。
 * 会期の並びと、委員会の審査がある会期は、ヘッダーと同じ覚えたもの（getAllCouncilSessions・getSessionIdsWithCommitteeReviews）を使う。
 * 表に無い氏名では呼ばない（ページが先に 404 にする）
 */
export async function getMemberPageRows(name: string): Promise<MemberPageRows> {
  return _getCached(name);
}

const _getCached = unstable_cache(
  async (name: string): Promise<MemberPageRows> => {
    const member = membersData.members.find((m) => m.name === name);
    const [questions, bills] = await Promise.all([
      findMemberQuestions(name),
      member ? findPublishedBillsByIds(reviewBillIds(member)) : [],
    ]);
    return { questions, bills };
  },
  ["member-page-rows-v1"],
  {
    revalidate: DATA_CACHE_REVALIDATE_SECONDS,
    tags: [CACHE_TAGS.BILLS, CACHE_TAGS.GENERAL_QUESTIONS],
  }
);

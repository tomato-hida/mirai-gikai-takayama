import "server-only";
import { unstable_cache } from "next/cache";
import { CACHE_TAGS, DATA_CACHE_REVALIDATE_SECONDS } from "@/lib/cache-tags";
import { countQuestionsByMember } from "../repositories/members-repository";

/** 高山市版: 議員ごとの一般質問の回数（議員の一覧で使う。氏名 → 回数）。1つ覚える */
export async function getMemberQuestionCounts(): Promise<
  Record<string, number>
> {
  return _getCached();
}

const _getCached = unstable_cache(
  async (): Promise<Record<string, number>> => countQuestionsByMember(),
  ["member-question-counts-v1"],
  {
    revalidate: DATA_CACHE_REVALIDATE_SECONDS,
    tags: [CACHE_TAGS.GENERAL_QUESTIONS],
  }
);

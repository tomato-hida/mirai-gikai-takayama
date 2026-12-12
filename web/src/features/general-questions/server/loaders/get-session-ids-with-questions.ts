import "server-only";
import { unstable_cache } from "next/cache";
import { CACHE_TAGS } from "@/lib/cache-tags";
import { findSessionIdsWithPublishedQuestions } from "../repositories/general-questions-repository";

/** 高山市版: 公開の一般質問が1件以上ある会期の id */
export async function getSessionIdsWithQuestions(): Promise<string[]> {
  return _getCached();
}

const _getCached = unstable_cache(
  async (): Promise<string[]> => {
    return findSessionIdsWithPublishedQuestions();
  },
  ["session-ids-with-questions"],
  {
    revalidate: 600,
    tags: [CACHE_TAGS.GENERAL_QUESTIONS, CACHE_TAGS.COUNCIL_SESSIONS],
  }
);

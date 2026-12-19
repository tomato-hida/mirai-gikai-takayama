import "server-only";
import { unstable_cache } from "next/cache";
import { CACHE_TAGS, DATA_CACHE_REVALIDATE_SECONDS } from "@/lib/cache-tags";
import type { GeneralQuestion } from "../../shared/types";
import { findPublishedGeneralQuestionById } from "../repositories/general-questions-repository";

export async function getGeneralQuestionById(
  id: string
): Promise<GeneralQuestion | null> {
  return _getCached(id);
}

const _getCached = unstable_cache(
  async (id: string): Promise<GeneralQuestion | null> => {
    return findPublishedGeneralQuestionById(id);
  },
  // question_type の追加で戻り値のシェイプが変わったため v2 にバンプ
  ["general-question-by-id-v2"],
  {
    revalidate: DATA_CACHE_REVALIDATE_SECONDS,
    tags: [CACHE_TAGS.GENERAL_QUESTIONS],
  }
);

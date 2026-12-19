import { unstable_cache } from "next/cache";
import { CACHE_TAGS, DATA_CACHE_REVALIDATE_SECONDS } from "@/lib/cache-tags";
import type { CouncilSession } from "../../shared/types";
import { findAllCouncilSessions } from "../repositories/council-session-repository";

/**
 * 全定例会を開始日の降順で取得
 */
export async function getAllCouncilSessions(): Promise<CouncilSession[]> {
  return _getCachedAllCouncilSessions();
}

const _getCachedAllCouncilSessions = unstable_cache(
  async (): Promise<CouncilSession[]> => {
    return findAllCouncilSessions();
  },
  ["all-council-sessions"],
  {
    revalidate: DATA_CACHE_REVALIDATE_SECONDS,
    tags: [CACHE_TAGS.COUNCIL_SESSIONS],
  }
);

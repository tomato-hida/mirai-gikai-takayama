import "server-only";

import { unstable_cache } from "next/cache";
import { findLatestUpdatedAts } from "@/features/ai-readers/server/repositories/ai-readers-repository";
import { latestJapanDate } from "@/features/ai-readers/shared/latest-japan-date";
import { CACHE_TAGS, DATA_CACHE_REVALIDATE_SECONDS } from "@/lib/cache-tags";
import { readOrFallback } from "@/lib/read-or-fallback";
import {
  FOOTER_USAGI_FALLBACK_SLOT,
  pickFooterUsagiSlot,
} from "../../shared/usagi";

/**
 * 高山市版: フッターの兎の場所を、最終更新日（「AI で読む方へ」と同じ日付）から選ぶ。
 * データを入れ直してキャッシュを消すと、日付が変わり、場所も変わる。
 * DB が読めないときは、決まった1か所（それは覚えない。2026-12-19）。
 */
const getCachedFooterUsagiSlot = unstable_cache(
  async (): Promise<number> =>
    pickFooterUsagiSlot(latestJapanDate(await findLatestUpdatedAts())),
  ["footer-usagi-slot"],
  {
    revalidate: DATA_CACHE_REVALIDATE_SECONDS,
    tags: [
      CACHE_TAGS.BILLS,
      CACHE_TAGS.COUNCIL_SESSIONS,
      CACHE_TAGS.GENERAL_QUESTIONS,
    ],
  }
);

export function getFooterUsagiSlot(): Promise<number> {
  return readOrFallback(
    getCachedFooterUsagiSlot(),
    FOOTER_USAGI_FALLBACK_SLOT,
    "フッターの兎の場所"
  );
}

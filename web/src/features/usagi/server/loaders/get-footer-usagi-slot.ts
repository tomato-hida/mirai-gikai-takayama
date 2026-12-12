import "server-only";

import { unstable_cache } from "next/cache";
import { findLatestUpdatedAts } from "@/features/ai-readers/server/repositories/ai-readers-repository";
import { latestJapanDate } from "@/features/ai-readers/shared/latest-japan-date";
import { CACHE_TAGS } from "@/lib/cache-tags";
import {
  FOOTER_USAGI_FALLBACK_SLOT,
  pickFooterUsagiSlot,
} from "../../shared/usagi";

/**
 * 高山市版: フッターの兎の場所を、最終更新日（「AI で読む方へ」と同じ日付）から選ぶ。
 * データを入れ直してキャッシュを消すと、日付が変わり、場所も変わる。
 * DB が読めないときは、決まった1か所。
 */
export const getFooterUsagiSlot = unstable_cache(
  async (): Promise<number> => {
    try {
      return pickFooterUsagiSlot(latestJapanDate(await findLatestUpdatedAts()));
    } catch {
      return FOOTER_USAGI_FALLBACK_SLOT;
    }
  },
  ["footer-usagi-slot"],
  {
    revalidate: 600,
    tags: [
      CACHE_TAGS.BILLS,
      CACHE_TAGS.COUNCIL_SESSIONS,
      CACHE_TAGS.GENERAL_QUESTIONS,
    ],
  }
);

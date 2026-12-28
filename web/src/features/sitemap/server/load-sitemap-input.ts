import "server-only";

import { createPublicClient } from "@mirai-gikai/supabase";
import { findLatestUpdatedAts } from "@/features/ai-readers/server/repositories/ai-readers-repository";
import { latestJapanDate } from "@/features/ai-readers/shared/latest-japan-date";
import { mayorData } from "@/features/mayor/server/mayor-answers.generated";
import { mayorPageSlugs } from "@/features/mayor/shared/mayor";
import { membersData } from "@/features/members/shared/members-data.generated";
import { env } from "@/lib/env";
import type { SitemapInput } from "../shared/build-sitemap";

const PAGE_SIZE = 1000;
const MAX_PAGES = 50;

/** 公開側と同じ読み方（匿名の鍵・クッキーを持たない client）で、表を全部読む（1,000行ずつ） */
async function selectAll<T>(
  read: (
    from: number,
    to: number
  ) => PromiseLike<{ data: T[] | null; error: { message: string } | null }>,
  label: string
): Promise<T[]> {
  const out: T[] = [];
  for (let page = 0; page < MAX_PAGES; page++) {
    const from = page * PAGE_SIZE;
    const { data, error } = await read(from, from + PAGE_SIZE - 1);
    if (error) {
      throw new Error(`Failed to read ${label} for sitemap: ${error.message}`);
    }
    out.push(...(data ?? []));
    if (!data || data.length < PAGE_SIZE) return out;
  }
  throw new Error(`sitemap: ${label} がページの上限を超えた`);
}

/** 高山市版: サイトマップに要るものを DB から読む。published のものだけ */
export async function loadSitemapInput(): Promise<SitemapInput> {
  const supabase = createPublicClient();
  const [
    sessions,
    bills,
    billContents,
    questions,
    committeeReviews,
    updatedAts,
  ] = await Promise.all([
    selectAll(
      (f, t) =>
        supabase
          .from("council_sessions")
          .select("id, slug, updated_at")
          .order("start_date", { ascending: true })
          .order("id", { ascending: true })
          .range(f, t),
      "council_sessions"
    ),
    selectAll(
      (f, t) =>
        supabase
          .from("bills")
          .select("id, council_session_id, publish_status, updated_at")
          .eq("publish_status", "published")
          .order("id", { ascending: true })
          .range(f, t),
      "bills"
    ),
    selectAll(
      (f, t) =>
        supabase
          .from("bill_contents")
          .select("bill_id, updated_at")
          .order("id", { ascending: true })
          .range(f, t),
      "bill_contents"
    ),
    selectAll(
      (f, t) =>
        supabase
          .from("general_questions")
          .select("id, council_session_id, publish_status, updated_at")
          .eq("publish_status", "published")
          .order("id", { ascending: true })
          .range(f, t),
      "general_questions"
    ),
    selectAll(
      (f, t) =>
        supabase
          .from("bill_committee_reviews")
          .select("bill_id, updated_at")
          .order("id", { ascending: true })
          .range(f, t),
      "bill_committee_reviews"
    ),
    findLatestUpdatedAts(),
  ]);

  return {
    baseUrl: env.webUrl,
    lastUpdated: latestJapanDate(updatedAts),
    sessions,
    bills,
    billContents,
    questions,
    committeeReviews,
    memberNames: membersData.members.map((m) => m.name),
    mayorSlugs: mayorPageSlugs(mayorData),
  };
}

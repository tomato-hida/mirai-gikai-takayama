import "server-only";

import { createPublicClient } from "@mirai-gikai/supabase";

/** 最終更新日に使う表（会期・議案・議案の中身・一般質問・委員会の審査） */
const UPDATED_AT_TABLES = [
  "council_sessions",
  "bills",
  "bill_contents",
  "general_questions",
  "bill_committee_reviews",
] as const;

/** 委員会の審査の行の数（委員会の審査がある議案の数） */
export async function countCommitteeReviews(): Promise<number> {
  const supabase = createPublicClient();
  const { count, error } = await supabase
    .from("bill_committee_reviews")
    .select("id", { count: "exact", head: true });

  if (error) {
    throw new Error(`Failed to count committee reviews: ${error.message}`);
  }
  return count ?? 0;
}

/** 会期の名前を、開始日の古い順に返す */
export async function findCouncilSessionNamesOldestFirst(): Promise<string[]> {
  const supabase = createPublicClient();
  const { data, error } = await supabase
    .from("council_sessions")
    .select("name")
    .order("start_date", { ascending: true });

  if (error) {
    throw new Error(`Failed to fetch council session names: ${error.message}`);
  }
  return (data ?? []).map((row) => row.name);
}

/** 会期ごとの入口に出す会期（開始日の新しい順）。slug の無い会期はページが無いので入れない */
export async function findCouncilSessionsNewestFirst(): Promise<
  { id: string; name: string; slug: string }[]
> {
  const supabase = createPublicClient();
  const { data, error } = await supabase
    .from("council_sessions")
    .select("id, name, slug")
    .order("start_date", { ascending: false });

  if (error) {
    throw new Error(`Failed to fetch council sessions: ${error.message}`);
  }
  return (data ?? []).flatMap((s) =>
    s.slug ? [{ id: s.id, name: s.name, slug: s.slug }] : []
  );
}

/**
 * 会期の公開中の議案の数。会期ごとの議案の一覧のページ（findPublishedBillsByDietSession）と同じ絞り込み
 * （公開中で、やさしい版の中身がある議案）で数える
 */
export async function countPublishedBillsBySession(
  councilSessionId: string
): Promise<number> {
  const supabase = createPublicClient();
  const { count, error } = await supabase
    .from("bills")
    .select("id, bill_contents!inner (difficulty_level)", {
      count: "exact",
      head: true,
    })
    .eq("council_session_id", councilSessionId)
    .eq("publish_status", "published")
    .eq("bill_contents.difficulty_level", "normal");

  if (error) {
    throw new Error(`Failed to count bills by session: ${error.message}`);
  }
  return count ?? 0;
}

/** 5つの表それぞれで、いちばん新しい updated_at を返す（行が無い表は入れない） */
export async function findLatestUpdatedAts(): Promise<string[]> {
  const supabase = createPublicClient();
  const results = await Promise.all(
    UPDATED_AT_TABLES.map((table) =>
      supabase
        .from(table)
        .select("updated_at")
        .order("updated_at", { ascending: false })
        .limit(1)
    )
  );

  return results.flatMap(({ data, error }, i) => {
    if (error) {
      throw new Error(
        `Failed to fetch updated_at from ${UPDATED_AT_TABLES[i]}: ${error.message}`
      );
    }
    return (data ?? []).map((row) => row.updated_at);
  });
}

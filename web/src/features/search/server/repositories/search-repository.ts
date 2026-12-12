import "server-only";
import { createPublicClient } from "@mirai-gikai/supabase";
import type {
  BillSearchResult,
  CommitteeSearchResult,
  QuestionSearchResult,
} from "../../shared/types/search-types";
import {
  BILL_SEARCH_LIMIT,
  mergeBillSearchResults,
} from "../../shared/utils/merge-bill-search-results";
import { buildSearchPatterns } from "../../shared/utils/normalize-search-query";
import { buildSafeIlikePattern } from "../../shared/utils/sanitize-search-query";
import { findCommitteeExchangeCountsByBillIds } from "@/features/bill-committee-review/server/repositories/bill-committee-review-repository";
import { committeeQuestionCountField } from "@/features/bills/shared/utils/committee-question-count";

/**
 * テーブル未作成による失敗か（マイグレーション適用前の環境）。
 */
function isMissingTableError(error: { code?: string | null }): boolean {
  return error.code === "42P01" || error.code === "PGRST205";
}

/** 検索結果のカードに使う議案の項目（見出し・要約はやさしい版だけを取る） */
const BILL_RESULT_FIELDS = `
  id,
  bill_number,
  name,
  published_at,
  council_sessions (name),
  bills_tags (
    tags (label)
  ),
  bill_contents (title, summary)
`;

type BillResultRow = {
  id: string;
  bill_number: string;
  name: string;
  published_at: string | null;
  council_sessions: { name: string } | null;
  bills_tags: Array<{ tags: { label: string } | null }>;
  bill_contents: Array<{ title: string; summary: string | null }>;
};

function toBillSearchResult(bill: BillResultRow): BillSearchResult {
  // カードの見出し・要約は、どこで当たってもやさしい版で出す
  const normal = bill.bill_contents[0];
  return {
    id: bill.id,
    billNumber: bill.bill_number,
    title: normal?.title ?? bill.name,
    summary: normal?.summary ?? null,
    session: bill.council_sessions?.name ?? "",
    publishedAt: bill.published_at,
    tags: bill.bills_tags
      .map((bt) => bt.tags?.label)
      .filter((l): l is string => l != null),
  };
}

/**
 * 議案の検索（高山市版で拡張）。次の2つを合わせて、同じ議案は1件にまとめる。
 * 1. やさしい版・くわしい版の見出しと要約
 * 2. 正式な件名（bills.name）と議案番号（bills.bill_number）
 * 3. 委員会の審査の検索だけに使う文（bill_committee_reviews.search_text。論点・問い・答弁の要約など）
 * 数字は全角・半角のどちらで打っても当たる。議案番号が完全に一致する議案を先頭にする。
 */
export async function searchBills(query: string): Promise<BillSearchResult[]> {
  const patterns = buildSearchPatterns(query);
  if (patterns.length === 0) return [];

  const supabase = createPublicClient();
  const [contentsRes, billsRes, reviewsRes] = await Promise.all([
    supabase
      .from("bill_contents")
      .select(`bill_id, bills!inner (${BILL_RESULT_FIELDS})`)
      .eq("bills.publish_status", "published")
      .eq("bills.bill_contents.difficulty_level", "normal")
      .or(
        patterns
          .flatMap((p) => [`title.ilike.${p}`, `summary.ilike.${p}`])
          .join(",")
      )
      .order("created_at", { ascending: false })
      // やさしい版とくわしい版の2行が当たることがあるので多めに取り、あとでまとめる
      .limit(BILL_SEARCH_LIMIT * 2),
    supabase
      .from("bills")
      .select(BILL_RESULT_FIELDS)
      .eq("publish_status", "published")
      .eq("bill_contents.difficulty_level", "normal")
      .or(
        patterns
          .flatMap((p) => [`name.ilike.${p}`, `bill_number.ilike.${p}`])
          .join(",")
      )
      .order("published_at", { ascending: false })
      .limit(BILL_SEARCH_LIMIT),
    // 高山市版: 委員会の審査（search_text は検索だけに使い、画面には出さない）
    supabase
      .from("bill_committee_reviews")
      .select(`bill_id, bills!inner (${BILL_RESULT_FIELDS})`)
      .eq("bills.publish_status", "published")
      .eq("bills.bill_contents.difficulty_level", "normal")
      .or(patterns.map((p) => `search_text.ilike.${p}`).join(","))
      .order("created_at", { ascending: false })
      .limit(BILL_SEARCH_LIMIT),
  ]);

  if (contentsRes.error) {
    throw new Error(`Failed to search bills: ${contentsRes.error.message}`);
  }
  if (billsRes.error) {
    throw new Error(`Failed to search bills: ${billsRes.error.message}`);
  }
  // 表がまだ無い環境（マイグレーション適用前）では、委員会の審査の検索だけを飛ばす
  if (reviewsRes.error && !isMissingTableError(reviewsRes.error)) {
    throw new Error(
      `Failed to search committee reviews: ${reviewsRes.error.message}`
    );
  }

  const byContents = (contentsRes.data ?? []).map((row) =>
    toBillSearchResult(row.bills as unknown as BillResultRow)
  );
  const byBills = ((billsRes.data ?? []) as unknown as BillResultRow[]).map(
    toBillSearchResult
  );

  const byReviews = (reviewsRes.error ? [] : (reviewsRes.data ?? [])).map(
    (row) => toBillSearchResult(row.bills as unknown as BillResultRow)
  );

  const merged = mergeBillSearchResults(
    [byContents, byBills, byReviews],
    query
  );
  // 高山市版: どの言葉で当たった結果にも、委員会の質疑の数（札）を付ける
  const counts = await findCommitteeExchangeCountsByBillIds(
    merged.map((b) => b.id)
  );
  return merged.map((b) => ({
    ...b,
    ...committeeQuestionCountField(b.id, counts),
  }));
}

export async function searchGeneralQuestions(
  query: string
): Promise<QuestionSearchResult[]> {
  const like = buildSafeIlikePattern(query);
  if (!like) return [];

  const supabase = createPublicClient();
  const { data, error } = await supabase
    .from("general_questions")
    .select(
      `
      id,
      questioner_name,
      summary,
      topics,
      council_sessions (name)
    `
    )
    .eq("publish_status", "published")
    // 高山市版: 検索だけに使う文（search_text。議員名・大項目の題名・通告の小項目の文・答弁の要約）も探す。
    // 答弁の原文（answer_raw_text）は DB に入れないので探さない
    .or(
      `summary.ilike.${like},questioner_name.ilike.${like},search_text.ilike.${like}`
    )
    .order("created_at", { ascending: false })
    .limit(50);

  if (error) {
    if (isMissingTableError(error)) return [];
    throw new Error(`Failed to search questions: ${error.message}`);
  }

  return (data ?? []).map((row) => {
    const topics = Array.isArray(row.topics)
      ? (row.topics as Array<{ title: string }>)
      : [];
    const session =
      (row.council_sessions as { name: string } | null)?.name ?? "";
    return {
      id: row.id,
      questioner: row.questioner_name,
      topics: topics.map((t) => t.title),
      summary: row.summary,
      session,
    };
  });
}

type CommitteeMeetingSearchRow = {
  id: string;
  committee_name: string;
  committee_slug: string;
  meeting_date: string;
  title: string;
  summary: string | null;
};

const COMMITTEE_MEETING_SELECT = `
  id,
  committee_name,
  committee_slug,
  meeting_date,
  title,
  summary
` as const;

function toCommitteeResult(
  row: CommitteeMeetingSearchRow
): CommitteeSearchResult {
  return {
    id: row.id,
    committeeName: row.committee_name,
    committeeSlug: row.committee_slug,
    title: row.title,
    summary: row.summary,
    meetingDate: row.meeting_date,
    matchedTopics: [],
  };
}

export async function searchCommittees(
  query: string
): Promise<CommitteeSearchResult[]> {
  const like = buildSafeIlikePattern(query);
  if (!like) return [];

  const supabase = createPublicClient();

  const meetingsRes = await supabase
    .from("committee_meetings")
    .select(COMMITTEE_MEETING_SELECT)
    .eq("publish_status", "published")
    .or(
      `title.ilike.${like},summary.ilike.${like},committee_name.ilike.${like}`
    )
    .order("meeting_date", { ascending: false })
    .limit(50);

  if (meetingsRes.error) {
    if (isMissingTableError(meetingsRes.error)) return [];
    throw new Error(
      `Failed to search committees: ${meetingsRes.error.message}`
    );
  }

  const byId = new Map<string, CommitteeSearchResult>();
  for (const row of (meetingsRes.data ?? []) as CommitteeMeetingSearchRow[]) {
    byId.set(row.id, toCommitteeResult(row));
  }

  const topicsRes = await supabase
    .from("committee_meeting_topics")
    .select(
      `title, committee_meetings!inner (${COMMITTEE_MEETING_SELECT}, publish_status)`
    )
    .eq("committee_meetings.publish_status", "published")
    .or(`title.ilike.${like},summary.ilike.${like}`)
    .limit(100);

  if (topicsRes.error) {
    if (isMissingTableError(topicsRes.error)) {
      return [...byId.values()];
    }
    throw new Error(`Failed to search committees: ${topicsRes.error.message}`);
  }

  for (const row of (topicsRes.data ?? []) as Array<{
    title: string;
    committee_meetings: CommitteeMeetingSearchRow | null;
  }>) {
    const meeting = row.committee_meetings;
    if (!meeting) continue;
    const existing = byId.get(meeting.id) ?? toCommitteeResult(meeting);
    if (row.title && !existing.matchedTopics.includes(row.title)) {
      existing.matchedTopics.push(row.title);
    }
    byId.set(meeting.id, existing);
  }

  return [...byId.values()]
    .sort((a, b) => b.meetingDate.localeCompare(a.meetingDate))
    .slice(0, 50);
}

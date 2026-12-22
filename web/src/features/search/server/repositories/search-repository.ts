import "server-only";
import { createPublicClient } from "@mirai-gikai/supabase";
import type {
  BillSearchResult,
  CommitteeSearchResult,
  QuestionSearchResult,
  SearchResultGroup,
} from "../../shared/types/search-types";
import { fetchAllRows } from "../../shared/utils/fetch-all-rows";
import { buildSearchPatterns } from "../../shared/utils/normalize-search-query";
import {
  type BillHit,
  type BillTermHits,
  pickInOrder,
  rankBillHits,
  rankQuestionHits,
  SEARCH_RESULT_LIMIT,
} from "../../shared/utils/rank-search-hits";
import { buildSafeIlikePattern } from "../../shared/utils/sanitize-search-query";
import { splitSearchTerms } from "../../shared/utils/split-search-terms";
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

/** 当たった議案を並べるための列だけ（カードの中身は、出す分だけあとで取る） */
const BILL_HIT_FIELDS = "id, bill_number, council_sessions (start_date)";

type BillHitRow = {
  id: string;
  bill_number: string;
  council_sessions: { start_date: string } | null;
};

function toBillHit(row: BillHitRow): BillHit {
  return {
    id: row.id,
    billNumber: row.bill_number,
    sessionStartDate: row.council_sessions?.start_date ?? null,
  };
}

/** 1つの言葉で当たる、公開している議案を全部取る */
async function findBillHitsByTerm(term: string): Promise<BillTermHits> {
  const patterns = buildSearchPatterns(term);
  const orFilter = (columns: string[]) =>
    patterns
      .flatMap((p) => columns.map((column) => `${column}.ilike.${p}`))
      .join(",");

  const supabase = createPublicClient();
  const [contentsRes, billsRes, reviewsRes] = await Promise.all([
    fetchAllRows((from, to) =>
      supabase
        .from("bill_contents")
        .select(`id, bills!inner (${BILL_HIT_FIELDS})`, { count: "exact" })
        .eq("bills.publish_status", "published")
        .or(orFilter(["title", "summary"]))
        .order("id")
        .range(from, to)
    ),
    fetchAllRows((from, to) =>
      supabase
        .from("bills")
        .select(BILL_HIT_FIELDS, { count: "exact" })
        .eq("publish_status", "published")
        .or(orFilter(["name", "bill_number"]))
        .order("id")
        .range(from, to)
    ),
    // 委員会の審査（search_text は検索だけに使い、画面には出さない）
    fetchAllRows((from, to) =>
      supabase
        .from("bill_committee_reviews")
        .select(`id, bills!inner (${BILL_HIT_FIELDS})`, { count: "exact" })
        .eq("bills.publish_status", "published")
        .or(orFilter(["search_text"]))
        .order("id")
        .range(from, to)
    ),
  ]);

  if (contentsRes.error) {
    throw new Error(`Failed to search bills: ${contentsRes.error.message}`);
  }
  if (billsRes.error) {
    throw new Error(`Failed to search bills: ${billsRes.error.message}`);
  }
  // 表がまだ無い環境（マイグレーション適用前）では、委員会の審査の検索だけを飛ばす（data は空）
  if (reviewsRes.error && !isMissingTableError(reviewsRes.error)) {
    throw new Error(
      `Failed to search committee reviews: ${reviewsRes.error.message}`
    );
  }

  return {
    main: [
      ...contentsRes.data.map((row) => toBillHit(row.bills)),
      ...billsRes.data.map(toBillHit),
    ],
    reviews: reviewsRes.data.map((row) => toBillHit(row.bills)),
  };
}

/** カードに出す議案を、渡した id の順に取る */
async function findBillCards(ids: string[]): Promise<BillSearchResult[]> {
  if (ids.length === 0) return [];
  const supabase = createPublicClient();
  const [{ data, error }, counts] = await Promise.all([
    supabase
      .from("bills")
      .select(BILL_RESULT_FIELDS)
      .eq("publish_status", "published")
      .eq("bill_contents.difficulty_level", "normal")
      .in("id", ids),
    // どの言葉で当たった結果にも、委員会の質疑の数（札）を付ける
    findCommitteeExchangeCountsByBillIds(ids),
  ]);
  if (error) {
    throw new Error(`Failed to fetch bills: ${error.message}`);
  }
  return pickInOrder(ids, data as unknown as BillResultRow[]).map((row) => ({
    ...toBillSearchResult(row),
    ...committeeQuestionCountField(row.id, counts),
  }));
}

/**
 * 議案の検索（高山市版で拡張）。空白で区切った言葉の、全部が当たる議案を探す。探す所は次の3つで、
 * 言葉ごとに別の所で当たってもよい。
 * 1. やさしい版・くわしい版の見出しと要約
 * 2. 正式な件名（bills.name）と議案番号（bills.bill_number）
 * 3. 委員会の審査の検索だけに使う文（bill_committee_reviews.search_text。論点・問い・答弁の要約など）
 * 数字は全角・半角のどちらで打っても当たる。
 *
 * 当たった議案の id と、並べるのに要る列だけを全部取り、数えて並べてから（rankBillHits）、出す分の中身を取る。
 */
export async function searchBills(
  query: string
): Promise<SearchResultGroup<BillSearchResult>> {
  const hitsByTerm = await Promise.all(
    splitSearchTerms(query).map(findBillHitsByTerm)
  );
  const ranked = rankBillHits(hitsByTerm, query);
  const items = await findBillCards(
    ranked.slice(0, SEARCH_RESULT_LIMIT).map((hit) => hit.id)
  );
  return { total: ranked.length, items };
}

/** 一般質問の検索。空白で区切った言葉の、全部が当たるものを探す（探し方は議案と同じく、並べてから中身を取る） */
export async function searchGeneralQuestions(
  query: string
): Promise<SearchResultGroup<QuestionSearchResult>> {
  // 言葉ごとに、数字の全角・半角のどれかで当たればよい（議案と同じ）
  const patternsByTerm = splitSearchTerms(query).map(buildSearchPatterns);
  if (patternsByTerm.length === 0) return { total: 0, items: [] };

  const supabase = createPublicClient();
  const hitsRes = await fetchAllRows((from, to) => {
    let request = supabase
      .from("general_questions")
      .select(
        "id, session_day, question_order, council_sessions (start_date)",
        {
          count: "exact",
        }
      )
      .eq("publish_status", "published");
    // 高山市版: 検索だけに使う文（search_text。議員名・大項目の題名・通告の小項目の文・答弁の要約）も探す。
    // 答弁の原文（answer_raw_text）は DB に入れないので探さない。
    // .or() を重ねると、全部を満たすものになる（言葉ごとに別の列で当たってもよい）
    for (const patterns of patternsByTerm) {
      request = request.or(
        patterns
          .flatMap((p) => [
            `summary.ilike.${p}`,
            `questioner_name.ilike.${p}`,
            `search_text.ilike.${p}`,
          ])
          .join(",")
      );
    }
    return request.order("id").range(from, to);
  });
  if (hitsRes.error) {
    if (isMissingTableError(hitsRes.error)) return { total: 0, items: [] };
    throw new Error(`Failed to search questions: ${hitsRes.error.message}`);
  }

  const ranked = rankQuestionHits(
    hitsRes.data.map((row) => ({
      id: row.id,
      sessionStartDate: row.council_sessions?.start_date ?? null,
      sessionDay: row.session_day,
      questionOrder: row.question_order,
    }))
  );
  const ids = ranked.slice(0, SEARCH_RESULT_LIMIT).map((hit) => hit.id);
  if (ids.length === 0) return { total: 0, items: [] };

  const { data, error } = await supabase
    .from("general_questions")
    .select("id, questioner_name, summary, topics, council_sessions (name)")
    .eq("publish_status", "published")
    .in("id", ids);
  if (error) {
    throw new Error(`Failed to fetch questions: ${error.message}`);
  }

  const items = pickInOrder(ids, data).map((row) => {
    const topics = Array.isArray(row.topics)
      ? (row.topics as Array<{ title: string }>)
      : [];
    return {
      id: row.id,
      questioner: row.questioner_name,
      topics: topics.map((t) => t.title),
      summary: row.summary,
      session: row.council_sessions?.name ?? "",
    };
  });
  return { total: ranked.length, items };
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

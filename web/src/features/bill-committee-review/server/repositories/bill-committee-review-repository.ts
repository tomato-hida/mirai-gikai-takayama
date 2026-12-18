import "server-only";
import { createAdminClient, createPublicClient } from "@mirai-gikai/supabase";
import type {
  CommitteeReviewBody,
  CommitteeReviewListRecord,
  CommitteeReviewRecord,
} from "../../shared/types";
import { petitionListCounts } from "../../shared/utils/build-committee-review-list";

/** 表がまだ無い（マイグレーション前）ときは、空として扱う */
function isMissingTableError(error: { code?: string | null }): boolean {
  return error.code === "42P01" || error.code === "PGRST205";
}

/**
 * 高山市版: 議案の委員会の審査を取る（委員会の名前の順）。
 * 検索だけに使う search_text は取らない。
 */
export async function findCommitteeReviewsByBillId(
  billId: string
): Promise<CommitteeReviewRecord[]> {
  return selectCommitteeReviewsByBillId(createPublicClient(), billId);
}

/**
 * 管理者用（プレビュー）: 下書きの議案の委員会の審査も読めるよう、service role で読む。
 */
export async function findCommitteeReviewsByBillIdAdmin(
  billId: string
): Promise<CommitteeReviewRecord[]> {
  return selectCommitteeReviewsByBillId(createAdminClient(), billId);
}

async function selectCommitteeReviewsByBillId(
  supabase: ReturnType<typeof createPublicClient>,
  billId: string
): Promise<CommitteeReviewRecord[]> {
  const { data, error } = await supabase
    .from("bill_committee_reviews")
    .select("committee_name, ronten_date, shinsa_dates, review")
    .eq("bill_id", billId)
    .order("committee_name", { ascending: true });

  if (error) {
    throw new Error(`Failed to fetch committee reviews: ${error.message}`);
  }

  return (data ?? []).map((row) => ({
    committee_name: row.committee_name,
    ronten_date: row.ronten_date,
    shinsa_dates: row.shinsa_dates,
    // review は jsonb。形は convert_sessions.py が作り、verify_seed.py で確かめてある
    review: row.review as unknown as CommitteeReviewBody,
  }));
}

type ListRow = {
  committee_name: string;
  committee_order: number;
  ronten_date: string | null;
  shinsa_dates: string[];
  exchange_count: number;
  point_count: number;
  no_question_point_count: number;
  untouched_count: number;
  joint_key: string | null;
  discussion_statement_count: number;
  part_count: number;
  /** 連合審査会の名前（review の rengou.name。連合審査会の議案だけ。ほかは null） */
  rengou_name: string | null;
  /** 閉会中の継続審査で決した日（review の keizoku.decision.date。継続審査の議案だけ。ほかは null） */
  keizoku_decision_date: string | null;
  /** どの議案についての問いかの札（review の about_bills.tagged。札がある一括審査だけ。ほかは null） */
  about_bills_tagged: string[][] | null;
  /** 討議をするかを起立で決めた所の結果（review の discussion.proposal.result。ある議案だけ。ほかは null） */
  proposal_result: "held" | "not_held" | null;
  /** 採決のあとの協議の始めの言葉（review の after_vote.opening。ある議案だけ。ほかは null。有無だけに使う） */
  after_vote_opening: string | null;
  /** 請願の審査の結果（review の petition.result。請願の審査だけ。ほかは null） */
  petition_result: string | null;
  /** 参考人招致のやり取り（review の petition.hearing.exchanges。請願の審査だけ。答えた人の種類を数えるのに使う） */
  petition_hearing_exchanges: { answers: { role: string }[] }[] | null;
  bills: {
    id: string;
    bill_number: string;
    name: string;
    bill_contents: { title: string | null }[] | { title: string | null } | null;
  } | null;
};

/**
 * 高山市版: 会期の委員会の審査の一覧（数の列と、やさしい版の見出しだけ）。
 * review（jsonb）と search_text は引かない（連合審査会の名前・継続審査の日・どの議案についての問いかの札の一覧・
 * 討議をするかを起立で決めた所の結果・採決のあとの協議の有無・請願の審査の結果と参考人招致のやり取りだけ、review の中の値を引く）。
 * 公開中の議案だけ。
 */
export async function findCommitteeReviewListBySession(
  councilSessionId: string
): Promise<CommitteeReviewListRecord[]> {
  const supabase = createPublicClient();
  const { data, error } = await supabase
    .from("bill_committee_reviews")
    .select(
      `committee_name, committee_order, ronten_date, shinsa_dates,
       exchange_count, point_count, no_question_point_count, untouched_count,
       joint_key, discussion_statement_count, part_count,
       rengou_name:review->rengou->>name,
       keizoku_decision_date:review->keizoku->decision->>date,
       about_bills_tagged:review->about_bills->tagged,
       proposal_result:review->discussion->proposal->>result,
       after_vote_opening:review->after_vote->>opening,
       petition_result:review->petition->>result,
       petition_hearing_exchanges:review->petition->hearing->exchanges,
       bills!inner (id, bill_number, name, bill_contents (title))`
    )
    .eq("bills.council_session_id", councilSessionId)
    .eq("bills.publish_status", "published")
    .eq("bills.bill_contents.difficulty_level", "normal");

  if (error) {
    if (isMissingTableError(error)) return [];
    throw new Error(`Failed to fetch committee review list: ${error.message}`);
  }

  return ((data ?? []) as unknown as ListRow[]).flatMap((row) => {
    const bill = row.bills;
    if (!bill) return [];
    const contents = Array.isArray(bill.bill_contents)
      ? bill.bill_contents[0]
      : bill.bill_contents;
    return [
      {
        billId: bill.id,
        billNumber: bill.bill_number,
        title: contents?.title || bill.name,
        committeeName: row.committee_name,
        committeeOrder: row.committee_order,
        rontenDate: row.ronten_date,
        shinsaDates: row.shinsa_dates,
        exchangeCount: row.exchange_count,
        pointCount: row.point_count,
        noQuestionPointCount: row.no_question_point_count,
        untouchedCount: row.untouched_count,
        jointKey: row.joint_key,
        discussionStatementCount: row.discussion_statement_count,
        partCount: row.part_count,
        rengouName: row.rengou_name ?? null,
        keizoku: Boolean(row.keizoku_decision_date),
        aboutBillsTagged: row.about_bills_tagged ?? null,
        proposalResult: row.proposal_result ?? null,
        afterVote: Boolean(row.after_vote_opening),
        petition: row.petition_result
          ? petitionListCounts(
              row.petition_result,
              row.petition_hearing_exchanges ?? []
            )
          : null,
      },
    ];
  });
}

/** 高山市版: 委員会の審査が1件以上ある会期の id（公開中の議案だけ。重ねない） */
export async function findSessionIdsWithCommitteeReviews(): Promise<string[]> {
  const supabase = createPublicClient();
  const { data, error } = await supabase
    .from("bill_committee_reviews")
    .select("bills!inner (council_session_id, publish_status)")
    .eq("bills.publish_status", "published");

  if (error) {
    if (!isMissingTableError(error)) {
      console.error("Failed to fetch sessions with committee reviews:", error);
    }
    return [];
  }

  const ids = new Set<string>();
  for (const row of (data ?? []) as unknown as {
    bills: { council_session_id: string | null } | null;
  }[]) {
    if (row.bills?.council_session_id) ids.add(row.bills.council_session_id);
  }
  return [...ids];
}

/**
 * 高山市版: 議案のカードの札に使う、議案ごとの委員会の質疑の数（exchange_count）。
 * 1件に委員会が2つあれば足す。委員会の審査が無い議案は Map に入らない。
 */
export async function findCommitteeExchangeCountsByBillIds(
  billIds: string[]
): Promise<Map<string, number>> {
  const counts = new Map<string, number>();
  if (billIds.length === 0) return counts;

  const supabase = createPublicClient();
  const { data, error } = await supabase
    .from("bill_committee_reviews")
    .select("bill_id, exchange_count")
    .in("bill_id", billIds);

  if (error) {
    if (!isMissingTableError(error)) {
      console.error("Failed to fetch committee exchange counts:", error);
    }
    return counts;
  }

  for (const row of data ?? []) {
    counts.set(
      row.bill_id,
      (counts.get(row.bill_id) ?? 0) + row.exchange_count
    );
  }
  return counts;
}

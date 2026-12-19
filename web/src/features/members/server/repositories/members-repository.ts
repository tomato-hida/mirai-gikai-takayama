import "server-only";
import { createPublicClient } from "@mirai-gikai/supabase";
import type { MemberBillRow, MemberQuestionRow } from "../../shared/types";

/**
 * 高山市版: 議員のページの読み取り。どれも公開側の client（read-guard を通る）で読む。
 * 一般質問は軽い列だけ（topics・原文・search_text は読まない）。
 * 読めなかったときは read-guard が DbReadError を投げる（ここで null や空にしない）
 */

const QUESTION_SELECT =
  "id, council_session_id, question_date, question_order, session_day, summary, questioner_party" as const;

/** その議員の一般質問（公開中）。questioner_name で引く */
export async function findMemberQuestions(
  name: string
): Promise<MemberQuestionRow[]> {
  const supabase = createPublicClient();
  const { data, error } = await supabase
    .from("general_questions")
    .select(QUESTION_SELECT)
    .eq("questioner_name", name)
    .eq("publish_status", "published")
    .order("question_date", { ascending: true })
    .order("question_order", { ascending: true });
  if (error) {
    throw new Error(`Failed to fetch member questions: ${error.message}`);
  }
  return (data ?? []) as MemberQuestionRow[];
}

const PAGE_SIZE = 1000;
const MAX_PAGES = 20;

/** 議員ごとの一般質問の回数（公開中）。氏名だけを読む */
export async function countQuestionsByMember(): Promise<
  Record<string, number>
> {
  const supabase = createPublicClient();
  const counts: Record<string, number> = {};
  for (let page = 0; page < MAX_PAGES; page++) {
    const from = page * PAGE_SIZE;
    const { data, error } = await supabase
      .from("general_questions")
      .select("questioner_name")
      .eq("publish_status", "published")
      .order("id", { ascending: true })
      .range(from, from + PAGE_SIZE - 1);
    if (error) {
      throw new Error(`Failed to count member questions: ${error.message}`);
    }
    for (const row of data ?? []) {
      counts[row.questioner_name] = (counts[row.questioner_name] ?? 0) + 1;
    }
    if (!data || data.length < PAGE_SIZE) return counts;
  }
  throw new Error("countQuestionsByMember: ページの上限を超えた");
}

const ID_CHUNK = 100;

/** 議案（公開中）を id で引く。名前と会期だけ */
export async function findPublishedBillsByIds(
  ids: string[]
): Promise<MemberBillRow[]> {
  const supabase = createPublicClient();
  const out: MemberBillRow[] = [];
  for (let i = 0; i < ids.length; i += ID_CHUNK) {
    const { data, error } = await supabase
      .from("bills")
      .select("id, bill_number, name, council_session_id")
      .in("id", ids.slice(i, i + ID_CHUNK))
      .eq("publish_status", "published");
    if (error) {
      throw new Error(`Failed to fetch member bills: ${error.message}`);
    }
    out.push(...((data ?? []) as MemberBillRow[]));
  }
  return out;
}

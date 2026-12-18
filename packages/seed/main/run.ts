/**
 * 開発用 seed（高山市版）
 *
 * 高山市議会の定例会データ（takayama/data/*.json から生成した
 * takayama-data.generated.ts）だけを投入する。
 * テンプレートの架空データ（サンプル市の会期・議案・会派・委員会・一般質問など）は
 * packages/seed/template-sample/ に退避してあり、ここでは使わない。
 *
 * - 委員会（committee_id）・会派・会派別賛否は入れない
 * - 上程日・付託委員会・議決結果は status_note に「経過」の1行として入れる（12月分は空）
 * - 議案の区分（条例・予算・事件・報告・認定・人事・発議・請願）はタグとして付ける
 * - 一般質問（takayama/data/*.questions.json から生成）を general_questions に入れる
 * - 委員会の審査（takayama/committee/*.committee.json から生成）を bill_committee_reviews に入れる
 * - 議案と一般質問の id は生成物の値（UUID v5。convert_sessions.py の stable_id）で入れる。入れ直しても URL が変わらない
 * - publish_status は published（開発用。外部に置く場合は draft に戻すこと）
 */
import { randomUUID } from "node:crypto";
import type { Database } from "@mirai-gikai/supabase";
import { type InsertStats, insertInBatches } from "../shared/batch";
import { type AdminClient, clearAllData, createAdminClient } from "../shared/helper";
import { takayamaSeed } from "./takayama-data.generated";

type Tables = Database["public"]["Tables"];
type TableName = keyof Tables;

/**
 * 1つの表を、束に分けて入れる（packages/seed/shared/batch.ts）。
 * はじめは insert で送り、やり直しのときだけ、表のキー（onConflict）で重なりを飛ばす upsert で送る。
 * 入れ終わったら、表の行の数が送った行の数と同じかを確かめる（seed は表を消してから入れるので、同じになるはず）。
 */
async function insertTable<T extends TableName>(
  supabase: AdminClient,
  table: T,
  rows: Tables[T]["Insert"][],
  onConflict: string
): Promise<InsertStats> {
  const stats = await insertInBatches(table, rows, async (batch, retry) => {
    // supabase-js の型は表の名前ごとに分かれるので、ここでは表を1つに決めずに送る
    const q = supabase.from(table as "tags");
    const { error } = retry
      ? await q.upsert(batch as Tables["tags"]["Insert"][], {
          onConflict,
          ignoreDuplicates: true,
        })
      : await q.insert(batch as Tables["tags"]["Insert"][]);
    return { error: error ? error.message : null };
  });
  const { count, error } = await supabase
    .from(table as "tags")
    .select("*", { count: "exact", head: true });
  if (error || count !== rows.length) {
    throw new Error(
      `${table}: 入れたあとの行の数が合いません（送った ${rows.length} 件、表には ${count ?? "?"} 件）${error ? ` ${error.message}` : ""}`
    );
  }
  console.log(
    `✅ Inserted ${rows.length} ${table}（束 ${stats.batches}・やり直し ${stats.retries}・いちばん大きい要求 ${(stats.maxRequestBytes / 1_000_000).toFixed(2)}MB）`
  );
  return stats;
}

async function seedDatabase() {
  const supabase = createAdminClient();
  console.log("🌱 Starting database seeding (高山市)...");

  try {
    // ---- 入れる行を、表を消す前に全部組み立てる（消してから入れ終わるまでの時間を短くするため） ----
    // 会期とタグの id は、ここで決める（前は DB が決めていた。どちらも seed のたびに変わる値で、中身は同じ）
    const sessionRows: Tables["council_sessions"]["Insert"][] =
      takayamaSeed.sessions.map((s) => ({ id: randomUUID(), ...s }));
    const sessionIdBySlug = new Map(
      sessionRows.map((s) => [s.slug ?? "", s.id as string])
    );
    const tagRows: Tables["tags"]["Insert"][] = takayamaSeed.tags.map((t) => ({
      id: randomUUID(),
      ...t,
    }));
    const tagIdByLabel = new Map(tagRows.map((t) => [t.label, t.id as string]));

    // 議案
    const billRows: Tables["bills"]["Insert"][] = takayamaSeed.bills.map((b) => {
      const sessionId = sessionIdBySlug.get(b.session_slug);
      if (!sessionId) {
        throw new Error(`Council session not found: ${b.session_slug}`);
      }
      return {
        // id は生成物の UUID v5（会期の slug と議案番号から決まる）。入れ直しても詳細ページの URL が変わらない
        id: b.id,
        name: b.name,
        bill_number: b.bill_number,
        status: b.status,
        status_note: b.status_note,
        publish_status: b.publish_status,
        published_at: b.published_at,
        pdf_url: b.pdf_url,
        council_session_id: sessionId,
      };
    });
    // 議案番号は会期の中で一意（高山市は暦年ごとに番号を振り直すため、会期と番号の組で引く）
    const billKey = (sessionId: string | null, billNumber: string) =>
      `${sessionId ?? ""}|${billNumber}`;
    const billIdByKey = new Map(
      billRows.map((b) => [
        billKey(b.council_session_id ?? null, b.bill_number ?? ""),
        b.id as string,
      ])
    );

    // 難易度別の本文と、区分タグの関連付け
    const contentRows: Tables["bill_contents"]["Insert"][] = [];
    const billTagRows: Tables["bills_tags"]["Insert"][] = [];
    for (const b of takayamaSeed.bills) {
      const billId = billIdByKey.get(
        billKey(sessionIdBySlug.get(b.session_slug) ?? null, b.bill_number)
      );
      if (!billId) {
        throw new Error(`Bill not found: ${b.session_slug} ${b.bill_number}`);
      }
      for (const level of ["normal", "hard"] as const) {
        contentRows.push({
          bill_id: billId,
          difficulty_level: level,
          ...b.contents[level],
        });
      }
      const tagId = tagIdByLabel.get(b.category);
      if (!tagId) {
        throw new Error(`Tag not found: ${b.category}`);
      }
      billTagRows.push({ bill_id: billId, tag_id: tagId });
    }

    // 一般質問（答弁・議席番号・原文は空）
    const questionRows: Tables["general_questions"]["Insert"][] =
      takayamaSeed.generalQuestions.map(({ session_slug, ...q }) => {
        const sessionId = sessionIdBySlug.get(session_slug);
        if (!sessionId) {
          throw new Error(`Council session not found: ${session_slug}`);
        }
        return {
          ...q,
          // topics は jsonb。生成ファイルの型（interface）を DB の Json 型として渡す
          topics: q.topics as unknown as Tables["general_questions"]["Insert"]["topics"],
          council_session_id: sessionId,
        };
      });

    // 委員会の審査（議案ごと。会期と議案番号から bill_id を引く。引けなければ止める）
    // id は、やり直しで同じ行が2回入らないように、ここで決める（前は DB が決めていた。seed のたびに変わる値）
    const reviewRows: Tables["bill_committee_reviews"]["Insert"][] =
      takayamaSeed.committeeReviews.map(
        ({ session_slug, bill_number, ...r }) => {
          const billId = billIdByKey.get(
            billKey(sessionIdBySlug.get(session_slug) ?? null, bill_number)
          );
          if (!billId) {
            throw new Error(
              `Bill not found for committee review: ${session_slug} ${bill_number}`
            );
          }
          return {
            id: randomUUID(),
            ...r,
            // review は jsonb。生成ファイルの型（interface）を DB の Json 型として渡す
            review:
              r.review as unknown as Tables["bill_committee_reviews"]["Insert"]["review"],
            bill_id: billId,
          };
        }
      );

    // ---- 消して、入れる（順は前と同じ） ----
    const t0 = Date.now();
    await clearAllData(supabase);
    const stats: InsertStats[] = [];
    stats.push(await insertTable(supabase, "council_sessions", sessionRows, "id"));
    stats.push(await insertTable(supabase, "tags", tagRows, "id"));
    stats.push(await insertTable(supabase, "bills", billRows, "id"));
    stats.push(
      await insertTable(supabase, "bill_contents", contentRows, "bill_id,difficulty_level")
    );
    stats.push(await insertTable(supabase, "bills_tags", billTagRows, "bill_id,tag_id"));
    stats.push(await insertTable(supabase, "general_questions", questionRows, "id"));
    stats.push(await insertTable(supabase, "bill_committee_reviews", reviewRows, "id"));
    const sec = ((Date.now() - t0) / 1000).toFixed(1);

    console.log("🎉 Database seeding completed successfully!");
    console.log("\n📊 Summary:");
    console.log(`  Council Sessions: ${sessionRows.length}`);
    console.log(`  Tags: ${tagRows.length}`);
    console.log(`  Bills: ${billRows.length}`);
    console.log(`  Bill Contents: ${contentRows.length}`);
    console.log(`  Bills-Tags Relations: ${billTagRows.length}`);
    console.log(`  General Questions: ${questionRows.length}`);
    console.log(`  Committee Reviews: ${reviewRows.length}`);
    console.log(
      `  束の数 ${stats.reduce((a, s) => a + s.batches, 0)}・やり直し ${stats.reduce((a, s) => a + s.retries, 0)}・いちばん大きい要求 ${(Math.max(...stats.map((s) => s.maxRequestBytes)) / 1_000_000).toFixed(2)}MB・消してから入れ終わるまで ${sec}秒`
    );
    for (const s of takayamaSeed.sessions) {
      const n = takayamaSeed.bills.filter(
        (b) => b.session_slug === s.slug
      ).length;
      console.log(`  - ${s.name}: ${n} bills`);
    }
  } catch (error) {
    console.error("❌ Error seeding database:", error);
    process.exit(1);
  }
}

seedDatabase();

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
import type { Database } from "@mirai-gikai/supabase";
import { clearAllData, createAdminClient } from "../shared/helper";
import { takayamaSeed } from "./takayama-data.generated";

type Tables = Database["public"]["Tables"];

async function seedDatabase() {
  const supabase = createAdminClient();
  console.log("🌱 Starting database seeding (高山市)...");

  try {
    await clearAllData(supabase);

    // 会期
    const { data: sessions, error: sessionsError } = await supabase
      .from("council_sessions")
      .insert(takayamaSeed.sessions)
      .select("id, slug");
    if (sessionsError || !sessions) {
      throw new Error(
        `Failed to insert council sessions: ${sessionsError?.message}`
      );
    }
    const sessionIdBySlug = new Map(
      sessions.map((s) => [s.slug ?? "", s.id])
    );
    console.log(`✅ Inserted ${sessions.length} council sessions`);

    // タグ（議案の区分）
    const { data: tags, error: tagsError } = await supabase
      .from("tags")
      .insert(takayamaSeed.tags)
      .select("id, label");
    if (tagsError || !tags) {
      throw new Error(`Failed to insert tags: ${tagsError?.message}`);
    }
    const tagIdByLabel = new Map(tags.map((t) => [t.label, t.id]));
    console.log(`✅ Inserted ${tags.length} tags`);

    // 議案
    const billRows = takayamaSeed.bills.map((b) => {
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
    const { data: bills, error: billsError } = await supabase
      .from("bills")
      .insert(billRows)
      .select("id, bill_number, council_session_id");
    if (billsError || !bills) {
      throw new Error(`Failed to insert bills: ${billsError?.message}`);
    }
    // 議案番号は会期の中で一意（高山市は暦年ごとに番号を振り直すため、会期と番号の組で引く）
    const billKey = (sessionId: string | null, billNumber: string) =>
      `${sessionId ?? ""}|${billNumber}`;
    const billIdByKey = new Map(
      bills.map((b) => [billKey(b.council_session_id, b.bill_number), b.id])
    );
    console.log(`✅ Inserted ${bills.length} bills`);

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

    const { data: contents, error: contentsError } = await supabase
      .from("bill_contents")
      .insert(contentRows)
      .select("id");
    if (contentsError || !contents) {
      throw new Error(
        `Failed to insert bill contents: ${contentsError?.message}`
      );
    }
    console.log(`✅ Inserted ${contents.length} bill contents`);

    const { data: billTags, error: billTagsError } = await supabase
      .from("bills_tags")
      .insert(billTagRows)
      .select("bill_id");
    if (billTagsError || !billTags) {
      throw new Error(
        `Failed to insert bills-tags relations: ${billTagsError?.message}`
      );
    }
    console.log(`✅ Inserted ${billTags.length} bills-tags relations`);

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
    let questionCount = 0;
    if (questionRows.length > 0) {
      const { data: questions, error: questionsError } = await supabase
        .from("general_questions")
        .insert(questionRows)
        .select("id");
      if (questionsError || !questions) {
        throw new Error(
          `Failed to insert general questions: ${questionsError?.message}`
        );
      }
      questionCount = questions.length;
    }
    console.log(`✅ Inserted ${questionCount} general questions`);

    // 委員会の審査（議案ごと。会期と議案番号から bill_id を引く。引けなければ止める）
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
            ...r,
            // review は jsonb。生成ファイルの型（interface）を DB の Json 型として渡す
            review:
              r.review as unknown as Tables["bill_committee_reviews"]["Insert"]["review"],
            bill_id: billId,
          };
        }
      );
    let reviewCount = 0;
    if (reviewRows.length > 0) {
      const { data: reviews, error: reviewsError } = await supabase
        .from("bill_committee_reviews")
        .insert(reviewRows)
        .select("id");
      if (reviewsError || !reviews) {
        throw new Error(
          `Failed to insert committee reviews: ${reviewsError?.message}`
        );
      }
      reviewCount = reviews.length;
    }
    console.log(`✅ Inserted ${reviewCount} committee reviews`);

    console.log("🎉 Database seeding completed successfully!");
    console.log("\n📊 Summary:");
    console.log(`  Council Sessions: ${sessions.length}`);
    console.log(`  Tags: ${tags.length}`);
    console.log(`  Bills: ${bills.length}`);
    console.log(`  Bill Contents: ${contents.length}`);
    console.log(`  Bills-Tags Relations: ${billTags.length}`);
    console.log(`  General Questions: ${questionCount}`);
    console.log(`  Committee Reviews: ${reviewCount}`);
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

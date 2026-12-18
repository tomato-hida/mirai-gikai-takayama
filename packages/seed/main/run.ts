/**
 * 開発用・本番用の seed（高山市版）
 *
 * 高山市議会の定例会データ（takayama/data/*.json から生成した
 * takayama-data.generated.ts）だけを投入する。
 * テンプレートの架空データ（サンプル市の会期・議案・会派・委員会・一般質問など）は
 * packages/seed/template-sample/ に退避してあり、ここでは使わない。
 *
 * 打ち方（2026-12-19 から。packages/seed/shared/cli.ts）：
 * - `pnpm seed --sessions <slug>[,<slug>…]`：指した会期の行だけを、生成物のとおりにする。ほかの会期の行には触らない
 *   （会期の行は slug で引いて上書き・タグは label で引いて無いものだけ足す・議案・本文・タグの組・一般質問・委員会の審査は
 *   上書きしてから、生成物に無くなった行だけを消す）
 * - `pnpm seed --all`：いままでの形（全部の表を消して、全部入れる）
 * - 向き先がクラウドのときは、どちらかを書かないと何もせずに止まる。手元は、何も書かなければ --all
 *
 * - 委員会（committee_id）・会派・会派別賛否は入れない
 * - 上程日・付託委員会・議決結果は status_note に「経過」の1行として入れる
 * - 議案の区分（条例・予算・事件・報告・認定・人事・発議・請願）はタグとして付ける
 * - 一般質問（takayama/data/*.questions.json から生成）を general_questions に入れる
 * - 委員会の審査（takayama/committee/*.committee.json から生成）を bill_committee_reviews に入れる
 * - 議案と一般質問の id は生成物の値（UUID v5。convert_sessions.py の stable_id）で入れる。入れ直しても URL が変わらない
 * - 会期・タグ・委員会の審査の id は、seed の側で UUID v5 で決める（packages/seed/shared/ids.ts）
 * - publish_status は生成物のとおり
 */
import type { Database } from "@mirai-gikai/supabase";
import { type InsertStats, insertInBatches } from "../shared/batch";
import {
  type SeedMode,
  UsageError,
  parseSeedArgs,
  targetOf,
  unknownSlugs,
} from "../shared/cli";
import { type AdminClient, clearAllData, createAdminClient } from "../shared/helper";
import { sessionIdOf, tagIdOf } from "../shared/ids";
import {
  KEY_OF,
  NATURAL_KEY_OF,
  type SessionRows,
  buildSessionRows,
  countUpserts,
  surplusRows,
} from "../shared/rows";
import { takayamaSeed } from "./takayama-data.generated";

type Tables = Database["public"]["Tables"];
type TableName = keyof Tables;

const RETRY_WAITS_MS = [2_000, 5_000, 10_000];
const sleep = (ms: number) => new Promise<void>((r) => setTimeout(r, ms));

// ---- 試験用の仕掛け：SEED_TEST_FAIL_AFTER_BATCHES=N で、N 個目の束を送ったところで落ちる（手元に向けたときだけ効く） ----
let sentBatches = 0;
let failAfter = 0;
function afterBatchSent() {
  sentBatches++;
  if (failAfter > 0 && sentBatches >= failAfter) {
    console.error(`💥 試験用の仕掛け：束を ${sentBatches} 個送ったところで落とします（SEED_TEST_FAIL_AFTER_BATCHES）`);
    process.exit(3);
  }
}

/** 読み書きを、一時の誤りなら 2・5・10秒あけて3回までやり直す */
async function withRetry<T>(label: string, fn: () => Promise<{ data: T; error: { message: string } | null }>) {
  let last = "";
  for (let attempt = 0; attempt <= RETRY_WAITS_MS.length; attempt++) {
    if (attempt > 0) {
      console.log(`   ↻ ${label}：${RETRY_WAITS_MS[attempt - 1] / 1000}秒待って、やり直し ${attempt} 回目（前の原因: ${last.slice(0, 120)}）`);
      await sleep(RETRY_WAITS_MS[attempt - 1]);
    }
    try {
      const { data, error } = await fn();
      if (!error) return { data, retries: attempt };
      last = error.message;
    } catch (e) {
      last = e instanceof Error ? e.message : String(e);
    }
  }
  throw new Error(`${label}：やり直しても駄目でした。原因: ${last.slice(0, 300)}`);
}

function chunks<T>(xs: readonly T[], n: number): T[][] {
  const out: T[][] = [];
  for (let i = 0; i < xs.length; i += n) out.push(xs.slice(i, i + n));
  return out;
}

// ======================================================================
// --all：全部消して、全部入れる（いままでの形）
// ======================================================================

/**
 * 1つの表を、束に分けて入れる（packages/seed/shared/batch.ts）。
 * はじめは insert で送り、やり直しのときだけ、表のキー（onConflict）で重なりを飛ばす upsert で送る。
 * 入れ終わったら、表の行の数が送った行の数と同じかを確かめる（表を消してから入れるので、同じになるはず）。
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
      ? await q.upsert(batch as Tables["tags"]["Insert"][], { onConflict, ignoreDuplicates: true })
      : await q.insert(batch as Tables["tags"]["Insert"][]);
    if (!error) afterBatchSent();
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

async function seedAll(supabase: AdminClient) {
  // ---- 入れる行を、表を消す前に全部組み立てる（消してから入れ終わるまでの時間を短くするため） ----
  const sessionIdBySlug = new Map(takayamaSeed.sessions.map((s) => [s.slug, sessionIdOf(s.slug)]));
  const tagRows: Tables["tags"]["Insert"][] = takayamaSeed.tags.map((t) => ({ id: tagIdOf(t.label), ...t }));
  const tagIdByLabel = new Map(tagRows.map((t) => [t.label, t.id as string]));
  const per = buildSessionRows(takayamaSeed, sessionIdBySlug, tagIdByLabel);
  const sessionRows = per.map((p) => p.session);
  const billRows = per.flatMap((p) => p.bills);
  const contentRows = per.flatMap((p) => p.contents);
  const billTagRows = per.flatMap((p) => p.billTags);
  const questionRows = per.flatMap((p) => p.questions);
  const reviewRows = per.flatMap((p) => p.reviews);

  // ---- 消して、入れる（順は前と同じ） ----
  const t0 = Date.now();
  await clearAllData(supabase);
  const stats: InsertStats[] = [];
  stats.push(await insertTable(supabase, "council_sessions", sessionRows, "id"));
  stats.push(await insertTable(supabase, "tags", tagRows, "id"));
  stats.push(await insertTable(supabase, "bills", billRows, "id"));
  stats.push(await insertTable(supabase, "bill_contents", contentRows, "bill_id,difficulty_level"));
  stats.push(await insertTable(supabase, "bills_tags", billTagRows, "bill_id,tag_id"));
  stats.push(await insertTable(supabase, "general_questions", questionRows, "id"));
  stats.push(await insertTable(supabase, "bill_committee_reviews", reviewRows, "id"));
  const sec = ((Date.now() - t0) / 1000).toFixed(1);

  console.log("🎉 Database seeding completed successfully!（--all）");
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
  for (const p of per) console.log(`  - ${p.session.name}: ${p.bills.length} bills`);
}

// ======================================================================
// --sessions：指した会期の行だけを、生成物のとおりにする
// ======================================================================

interface TableResult {
  table: string;
  added: number;
  overwritten: number;
  deleted: number;
  batches: number;
  retries: number;
}

/** column の値が values のどれかの行を、小分けにして読む */
async function selectIn<R>(
  supabase: AdminClient,
  table: string,
  columns: string,
  column: string,
  values: readonly string[]
): Promise<{ rows: R[]; retries: number }> {
  const rows: R[] = [];
  let retries = 0;
  for (const part of chunks(values, 100)) {
    const r = await withRetry(`${table} を読む`, async () => {
      const res = await supabase.from(table as "tags").select(columns).in(column, part);
      return { data: (res.data ?? []) as unknown as R[], error: res.error };
    });
    rows.push(...r.data);
    retries += r.retries;
  }
  return { rows, retries };
}

/** column の値が values のどれかの行を、小分けにして消す */
async function deleteIn(supabase: AdminClient, table: string, column: string, values: readonly string[]) {
  let retries = 0;
  for (const part of chunks(values, 100)) {
    const r = await withRetry(`${table} を消す`, async () => {
      const res = await supabase.from(table as "tags").delete().in(column, part);
      return { data: null, error: res.error };
    });
    retries += r.retries;
  }
  return retries;
}

/** 束に分けて上書きする（upsert。やり直しも同じ形で送る。何度送っても同じ結果） */
async function upsertTable(supabase: AdminClient, table: string, rows: readonly object[], onConflict: string) {
  return insertInBatches(table, rows, async (batch) => {
    const { error } = await supabase
      .from(table as "tags")
      .upsert(batch as Tables["tags"]["Insert"][], { onConflict });
    if (!error) afterBatchSent();
    return { error: error ? error.message : null };
  });
}

async function countIn(supabase: AdminClient, table: string, column: string, values: readonly string[]) {
  let n = 0;
  for (const part of chunks(values, 100)) {
    const r = await withRetry(`${table} を数える`, async () => {
      const res = await supabase.from(table as "tags").select("*", { count: "exact", head: true }).in(column, part);
      return { data: res.count ?? 0, error: res.error };
    });
    n += r.data;
  }
  return n;
}

async function seedOneSession(supabase: AdminClient, p: SessionRows, existedBefore: boolean) {
  const t0 = Date.now();
  const sid = p.session.id as string;
  const results: TableResult[] = [];
  let readRetries = 0;

  // ---- 1. 会期の行（slug で引いた id のまま、中身を生成物に合わせる。無ければ足す） ----
  const st = await upsertTable(supabase, "council_sessions", [p.session], "id");
  results.push({
    table: "council_sessions",
    added: existedBefore ? 0 : 1,
    overwritten: existedBefore ? 1 : 0,
    deleted: 0,
    batches: st.batches,
    retries: st.retries,
  });

  // ---- 2. その会期の、いま DB にある行を読む（鍵の列だけ） ----
  const exBills = await selectIn<{ id: string; bill_number: string }>(supabase, "bills", "id,bill_number", "council_session_id", [sid]);
  const exQuestions = await selectIn<{ id: string; session_day: number; question_order: number }>(
    supabase, "general_questions", "id,session_day,question_order", "council_session_id", [sid]);
  const billIds = [...new Set([...exBills.rows.map((b) => b.id), ...p.bills.map((b) => b.id as string)])];
  const exContents = await selectIn<{ id: string; bill_id: string; difficulty_level: string }>(
    supabase, "bill_contents", "id,bill_id,difficulty_level", "bill_id", billIds);
  const exBillTags = await selectIn<{ bill_id: string; tag_id: string }>(supabase, "bills_tags", "bill_id,tag_id", "bill_id", billIds);
  const exReviews = await selectIn<{ id: string; bill_id: string; committee_name: string }>(
    supabase, "bill_committee_reviews", "id,bill_id,committee_name", "bill_id", billIds);
  readRetries += exBills.retries + exQuestions.retries + exContents.retries + exBillTags.retries + exReviews.retries;

  // ---- 3. 余った行を割り出す（before：一意の組が入れる行と重なる古い行。上書きの前に消す） ----
  const sBills = surplusRows(exBills.rows, p.bills, (r) => r.id, KEY_OF.bills, {
    existing: (r) => r.bill_number, wanted: NATURAL_KEY_OF.bills });
  const sQuestions = surplusRows(exQuestions.rows, p.questions, (r) => r.id, KEY_OF.general_questions, {
    existing: (r) => `${r.session_day}|${r.question_order}`, wanted: NATURAL_KEY_OF.general_questions });
  const sReviews = surplusRows(exReviews.rows, p.reviews, (r) => r.id, KEY_OF.bill_committee_reviews, {
    existing: (r) => `${r.bill_id}|${r.committee_name}`, wanted: NATURAL_KEY_OF.bill_committee_reviews });
  const sContents = surplusRows(exContents.rows, p.contents, (r) => `${r.bill_id}|${r.difficulty_level}`, KEY_OF.bill_contents);
  const sBillTags = surplusRows(exBillTags.rows, p.billTags, (r) => `${r.bill_id}|${r.tag_id}`, KEY_OF.bills_tags);

  let delRetries = 0;
  delRetries += await deleteIn(supabase, "bill_committee_reviews", "id", sReviews.before.map((r) => r.id));
  delRetries += await deleteIn(supabase, "general_questions", "id", sQuestions.before.map((r) => r.id));
  delRetries += await deleteIn(supabase, "bills", "id", sBills.before.map((r) => r.id));

  // ---- 4. 上書きする（親から順に。議案 → 本文・タグの組 → 一般質問 → 委員会の審査） ----
  const plan = [
    ["bills", p.bills, "id", KEY_OF.bills, new Set(exBills.rows.map((r) => r.id)), sBills],
    ["bill_contents", p.contents, "bill_id,difficulty_level", KEY_OF.bill_contents,
      new Set(exContents.rows.map((r) => `${r.bill_id}|${r.difficulty_level}`)), sContents],
    ["bills_tags", p.billTags, "bill_id,tag_id", KEY_OF.bills_tags,
      new Set(exBillTags.rows.map((r) => `${r.bill_id}|${r.tag_id}`)), sBillTags],
    ["general_questions", p.questions, "id", KEY_OF.general_questions, new Set(exQuestions.rows.map((r) => r.id)), sQuestions],
    ["bill_committee_reviews", p.reviews, "id", KEY_OF.bill_committee_reviews, new Set(exReviews.rows.map((r) => r.id)), sReviews],
  ] as const;
  for (const [table, rows, onConflict, keyOf, exKeys, surplus] of plan) {
    const s = await upsertTable(supabase, table, rows, onConflict);
    const c = countUpserts(rows as readonly object[], exKeys, keyOf as (r: object) => string);
    results.push({ table, ...c, deleted: surplus.before.length + surplus.after.length, batches: s.batches, retries: s.retries });
  }

  // ---- 5. 余った行を消す（子から先に。議案を消すと、本文・タグの組・審査も一緒に消える） ----
  delRetries += await deleteIn(supabase, "bill_committee_reviews", "id", sReviews.after.map((r) => r.id));
  for (const r of sBillTags.after) {
    const x = await withRetry("bills_tags を消す", async () => {
      const res = await supabase.from("bills_tags").delete().eq("bill_id", r.bill_id).eq("tag_id", r.tag_id);
      return { data: null, error: res.error };
    });
    delRetries += x.retries;
  }
  delRetries += await deleteIn(supabase, "bill_contents", "id", sContents.after.map((r) => r.id));
  delRetries += await deleteIn(supabase, "general_questions", "id", sQuestions.after.map((r) => r.id));
  delRetries += await deleteIn(supabase, "bills", "id", sBills.after.map((r) => r.id));

  // ---- 6. その会期の行の数が、生成物と合うかを確かめる ----
  const wantBillIds = p.bills.map((b) => b.id as string);
  const counts: [string, number, number][] = [
    ["bills", await countIn(supabase, "bills", "council_session_id", [sid]), p.bills.length],
    ["bill_contents", await countIn(supabase, "bill_contents", "bill_id", wantBillIds), p.contents.length],
    ["bills_tags", await countIn(supabase, "bills_tags", "bill_id", wantBillIds), p.billTags.length],
    ["general_questions", await countIn(supabase, "general_questions", "council_session_id", [sid]), p.questions.length],
    ["bill_committee_reviews", await countIn(supabase, "bill_committee_reviews", "bill_id", wantBillIds), p.reviews.length],
  ];
  const bad = counts.filter(([, a, b]) => a !== b);
  if (bad.length) {
    throw new Error(`${p.slug}: 入れたあとの行の数が合いません（${bad.map(([t, a, b]) => `${t} DB ${a}・生成物 ${b}`).join("、")}）`);
  }

  const sec = (Date.now() - t0) / 1000;
  const batches = results.reduce((a, r) => a + r.batches, 0);
  const retries = results.reduce((a, r) => a + r.retries, 0) + readRetries + delRetries;
  console.log(`✅ ${p.slug}（${p.session.name}）：${sec.toFixed(1)}秒・束 ${batches}・やり直し ${retries}`);
  for (const r of results) {
    console.log(`     ${r.table.padEnd(24)} 足した ${r.added}・上書きした ${r.overwritten}・消した ${r.deleted}（束 ${r.batches}）`);
  }
  console.log(`     行の数は生成物と同じ：${counts.map(([t, a]) => `${t} ${a}`).join("・")}`);
  return { batches, retries, sec };
}

async function seedSessions(supabase: AdminClient, slugs: string[]) {
  const t0 = Date.now();
  // ---- 会期とタグの id を、DB から引く（無いものは UUID v5 で決める） ----
  const dbSessions = await withRetry("council_sessions を読む", async () => {
    const r = await supabase.from("council_sessions").select("id,slug");
    return { data: r.data ?? [], error: r.error };
  });
  const sessionIdBySlug = new Map<string, string>();
  const existing = new Set<string>();
  for (const s of dbSessions.data) {
    if (s.slug) {
      sessionIdBySlug.set(s.slug, s.id);
      existing.add(s.slug);
    }
  }
  for (const s of takayamaSeed.sessions) if (!sessionIdBySlug.has(s.slug)) sessionIdBySlug.set(s.slug, sessionIdOf(s.slug));

  // タグ：label で引く。無いものだけ足す（あるものは触らない）
  const dbTags = await withRetry("tags を読む", async () => {
    const r = await supabase.from("tags").select("id,label");
    return { data: r.data ?? [], error: r.error };
  });
  const tagIdByLabel = new Map(dbTags.data.map((t) => [t.label, t.id]));
  const newTags = takayamaSeed.tags
    .filter((t) => !tagIdByLabel.has(t.label))
    .map((t) => ({ id: tagIdOf(t.label), ...t }));
  if (newTags.length) {
    await insertInBatches("tags", newTags, async (batch) => {
      const { error } = await supabase.from("tags").upsert(batch, { onConflict: "label", ignoreDuplicates: true });
      if (!error) afterBatchSent();
      return { error: error ? error.message : null };
    });
    // 同時に足された場合に備えて、引き直す
    const again = await withRetry("tags を読む", async () => {
      const r = await supabase.from("tags").select("id,label");
      return { data: r.data ?? [], error: r.error };
    });
    for (const t of again.data) tagIdByLabel.set(t.label, t.id);
    console.log(`🏷  タグを足した：${newTags.map((t) => t.label).join("・")}`);
  }

  const per = buildSessionRows(takayamaSeed, sessionIdBySlug, tagIdByLabel, slugs);
  const done: { slug: string; batches: number; retries: number; sec: number }[] = [];
  for (const p of per) {
    done.push({ slug: p.slug, ...(await seedOneSession(supabase, p, existing.has(p.slug))) });
  }
  const sec = ((Date.now() - t0) / 1000).toFixed(1);
  console.log("🎉 Database seeding completed successfully!（--sessions）");
  console.log(
    `  会期 ${done.length}・束の数 ${done.reduce((a, d) => a + d.batches, 0)}・やり直し ${done.reduce((a, d) => a + d.retries, 0)}・ぜんぶで ${sec}秒（ほかの会期の行には触っていない）`
  );
}

// ======================================================================

async function main() {
  const url = process.env.SUPABASE_URL;
  const target = targetOf(url);
  let mode: SeedMode;
  try {
    mode = parseSeedArgs(process.argv.slice(2), target);
  } catch (e) {
    if (e instanceof UsageError) {
      console.error(`❌ ${e.message}`);
      process.exit(1);
    }
    throw e;
  }
  if (mode.kind === "sessions") {
    const unknown = unknownSlugs(mode.slugs, takayamaSeed.sessions.map((s) => s.slug));
    if (unknown.length) {
      console.error(`❌ 生成物に無い会期です（何もしていません）：${unknown.join("、")}`);
      process.exit(1);
    }
  }
  if (process.env.SEED_TEST_FAIL_AFTER_BATCHES) {
    if (target !== "local") {
      console.error("❌ SEED_TEST_FAIL_AFTER_BATCHES は手元に向けたときだけ使えます（何もしていません）");
      process.exit(1);
    }
    failAfter = Number(process.env.SEED_TEST_FAIL_AFTER_BATCHES);
  }

  let host = "?";
  try {
    host = new URL(url ?? "").host;
  } catch {}
  console.log(
    `🌱 Starting database seeding (高山市)… 向き先：${target === "local" ? "手元" : "★クラウド★"}（${host}）・${mode.kind === "all" ? "--all（全部消して全部入れる）" : `--sessions ${mode.slugs.join(",")}`}`
  );
  const supabase = createAdminClient();
  try {
    if (mode.kind === "all") await seedAll(supabase);
    else await seedSessions(supabase, mode.slugs);
  } catch (error) {
    console.error("❌ Error seeding database:", error);
    process.exit(1);
  }
}

main();

/**
 * 生成物から、DB に入れる行を組み立てる（高山市版、2026-12-19）
 *
 * --all（全部消して全部入れる）と --sessions（指した会期だけ）の両方で、同じ組み立てを使う。
 * 会期の id とタグの id は、呼ぶ側が決めて渡す（--all は ids.ts の UUID v5、--sessions は DB にある id か UUID v5）。
 * DB を読まない・書かない（テストで中身を確かめられるように）。
 */
import type { Database } from "@mirai-gikai/supabase";
import { reviewIdOf } from "./ids";

type Tables = Database["public"]["Tables"];
export type Row<T extends keyof Tables> = Tables[T]["Insert"];

/** 生成物（takayama-data.generated.ts の takayamaSeed）の形のうち、ここで使う所 */
export interface SeedLike {
  sessions: { slug: string; name: string }[];
  tags: { label: string }[];
  bills: {
    id: string;
    session_slug: string;
    bill_number: string;
    name: string;
    category: string;
    status: Row<"bills">["status"];
    status_note: string | null;
    publish_status: Row<"bills">["publish_status"];
    published_at: string;
    pdf_url: string | null;
    contents: Record<"normal" | "hard", { title: string; summary: string; content: string }>;
  }[];
  generalQuestions: { id: string; session_slug: string }[];
  committeeReviews: { session_slug: string; bill_number: string; committee_name: string }[];
}

export interface SessionRows {
  slug: string;
  session: Row<"council_sessions">;
  bills: Row<"bills">[];
  contents: Row<"bill_contents">[];
  billTags: Row<"bills_tags">[];
  questions: Row<"general_questions">[];
  reviews: Row<"bill_committee_reviews">[];
}

/**
 * 指した会期（slugs。null なら全部）の行を、会期ごとに組み立てる。並びは生成物のとおり。
 * 引けない会期・議案・タグがあれば止める（前の run.ts と同じ）。
 */
export function buildSessionRows(
  seed: SeedLike,
  sessionIdBySlug: ReadonlyMap<string, string>,
  tagIdByLabel: ReadonlyMap<string, string>,
  slugs: readonly string[] | null = null
): SessionRows[] {
  const want = slugs ? new Set(slugs) : null;
  const out = new Map<string, SessionRows>();
  for (const s of seed.sessions) {
    if (want && !want.has(s.slug)) continue;
    const id = sessionIdBySlug.get(s.slug);
    if (!id) throw new Error(`Council session id not found: ${s.slug}`);
    out.set(s.slug, {
      slug: s.slug,
      session: { id, ...(s as Row<"council_sessions">) },
      bills: [],
      contents: [],
      billTags: [],
      questions: [],
      reviews: [],
    });
  }
  const of = (slug: string) => {
    const r = out.get(slug);
    if (!r && !want) throw new Error(`Council session not found: ${slug}`);
    return r;
  };

  // 議案番号は会期の中で一意（高山市は暦年ごとに番号を振り直すため、会期と番号の組で引く）
  const billIdByKey = new Map<string, string>();
  for (const b of seed.bills) {
    const r = of(b.session_slug);
    if (!r) continue;
    r.bills.push({
      // id は生成物の UUID v5（会期の slug と議案番号から決まる）。入れ直しても詳細ページの URL が変わらない
      id: b.id,
      name: b.name,
      bill_number: b.bill_number,
      status: b.status,
      status_note: b.status_note,
      publish_status: b.publish_status,
      published_at: b.published_at,
      pdf_url: b.pdf_url,
      council_session_id: r.session.id as string,
    });
    billIdByKey.set(`${b.session_slug}|${b.bill_number}`, b.id);
    for (const level of ["normal", "hard"] as const) {
      r.contents.push({ bill_id: b.id, difficulty_level: level, ...b.contents[level] });
    }
    const tagId = tagIdByLabel.get(b.category);
    if (!tagId) throw new Error(`Tag not found: ${b.category}`);
    r.billTags.push({ bill_id: b.id, tag_id: tagId });
  }

  // 一般質問（答弁・議席番号・原文は空）
  for (const { session_slug, ...q } of seed.generalQuestions) {
    const r = of(session_slug);
    if (!r) continue;
    r.questions.push({
      ...(q as unknown as Row<"general_questions">),
      council_session_id: r.session.id as string,
    });
  }

  // 委員会の審査（議案ごと。会期と議案番号から bill_id を引く。引けなければ止める）
  for (const { session_slug, bill_number, ...rv } of seed.committeeReviews) {
    const r = of(session_slug);
    if (!r) continue;
    const billId = billIdByKey.get(`${session_slug}|${bill_number}`);
    if (!billId) {
      throw new Error(`Bill not found for committee review: ${session_slug} ${bill_number}`);
    }
    r.reviews.push({
      ...(rv as unknown as Row<"bill_committee_reviews">),
      // id は (議案の id, 委員会の名前) から決まる UUID v5（ids.ts）。上書きで同じ行に当たる
      id: reviewIdOf(billId, rv.committee_name),
      bill_id: billId,
    });
  }
  return [...out.values()];
}

/** 行の鍵の作り方（表ごと）。上書きのキー（onConflict）と同じ列 */
export const KEY_OF = {
  bills: (r: { id?: string | null }) => String(r.id),
  bill_contents: (r: { bill_id: string; difficulty_level?: string | null }) =>
    `${r.bill_id}|${r.difficulty_level}`,
  bills_tags: (r: { bill_id: string; tag_id: string }) => `${r.bill_id}|${r.tag_id}`,
  general_questions: (r: { id?: string | null }) => String(r.id),
  bill_committee_reviews: (r: { id?: string | null }) => String(r.id),
} as const;

/** 表の一意の組（上書きのキーとは別の、表の UNIQUE）。古い行と新しい行がここで重なると、上書きの前に古い行を消す */
export const NATURAL_KEY_OF = {
  bills: (r: { bill_number?: string | null }) => String(r.bill_number),
  general_questions: (r: { session_day?: number | null; question_order?: number | null }) =>
    `${r.session_day}|${r.question_order}`,
  bill_committee_reviews: (r: { bill_id: string; committee_name: string }) =>
    `${r.bill_id}|${r.committee_name}`,
} as const;

export interface Surplus<T> {
  /** 上書きの前に消す行（表の一意の組が、入れる行と重なる古い行。委員会の審査の古い id の行など） */
  before: T[];
  /** 上書きのあとに消す行（生成物に無くなった行） */
  after: T[];
}

/**
 * DB にある行（existing）のうち、入れる行（wanted）に無い行（余った行）を割り出す。
 * naturalKey を渡したときは、余った行のうち一意の組が入れる行と重なるものを before に分ける。
 */
export function surplusRows<E, W>(
  existing: readonly E[],
  wanted: readonly W[],
  keyOfExisting: (r: E) => string,
  keyOfWanted: (r: W) => string,
  natural?: { existing: (r: E) => string; wanted: (r: W) => string }
): Surplus<E> {
  const wantKeys = new Set(wanted.map(keyOfWanted));
  const wantNatural = natural ? new Set(wanted.map(natural.wanted)) : null;
  const before: E[] = [];
  const after: E[] = [];
  for (const r of existing) {
    if (wantKeys.has(keyOfExisting(r))) continue;
    if (wantNatural && natural && wantNatural.has(natural.existing(r))) before.push(r);
    else after.push(r);
  }
  return { before, after };
}

/** 入れる行のうち、DB にもうある行（上書き）と、無い行（足す）の数 */
export function countUpserts<W>(
  wanted: readonly W[],
  existingKeys: ReadonlySet<string>,
  keyOf: (r: W) => string
): { added: number; overwritten: number } {
  let overwritten = 0;
  for (const r of wanted) if (existingKeys.has(keyOf(r))) overwritten++;
  return { added: wanted.length - overwritten, overwritten };
}

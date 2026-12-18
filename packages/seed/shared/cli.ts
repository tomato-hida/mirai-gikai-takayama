/**
 * seed の打ち方と向き先の判定、生成物どうしの比べ方（高山市版、2026-12-19）
 *
 * - `--all`：いままでの形（全部消して全部入れる）
 * - `--sessions a,b`：指した会期の行だけを、生成物のとおりにする（何度か付けてもよい）
 * - 向き先がクラウド（手元でない URL）のときは、どちらかを書かないと何もせずに止まる
 * - 手元（localhost・127.0.0.1・[::1]）のときは、何も書かなければ --all
 */

export const USAGE = [
  "打ち方：",
  "  pnpm seed --sessions <会期の slug>[,<会期の slug>…]   指した会期の行だけを、生成物のとおりにする",
  "  pnpm seed --all                                     全部の表を消して、全部の会期を入れ直す",
  "  （向き先が手元のときは、何も書かなければ --all。クラウドのときは、どちらかを必ず書く）",
  "どの会期を指せばよいか：pnpm seed:plan --from <前に本番へ入れたときのコミット>",
].join("\n");

export type SeedMode = { kind: "all" } | { kind: "sessions"; slugs: string[] };

export type Target = "local" | "cloud";

/** 向き先の判定。手元の名前だけを local にし、ほか（*.supabase.co を含む）は cloud とみなす */
export function targetOf(url: string | undefined): Target {
  let host = "";
  try {
    host = new URL(url ?? "").hostname;
  } catch {
    return "cloud";
  }
  return ["localhost", "127.0.0.1", "[::1]", "::1"].includes(host) ? "local" : "cloud";
}

export class UsageError extends Error {
  constructor(message: string) {
    super(`${message}\n${USAGE}`);
    this.name = "UsageError";
  }
}

/** 引数を読む。向き先がクラウドで何も書いていなければ UsageError */
export function parseSeedArgs(argv: readonly string[], target: Target): SeedMode {
  let all = false;
  const slugs: string[] = [];
  for (let i = 0; i < argv.length; i++) {
    const a = argv[i];
    if (a === "--") continue;
    if (a === "--all") {
      all = true;
    } else if (a === "--sessions" || a.startsWith("--sessions=")) {
      const v = a === "--sessions" ? argv[++i] : a.slice("--sessions=".length);
      if (!v || v.startsWith("--")) throw new UsageError("--sessions のあとに会期の slug がありません");
      slugs.push(...v.split(",").map((s) => s.trim()).filter(Boolean));
    } else {
      throw new UsageError(`知らない引数です: ${a}`);
    }
  }
  if (all && slugs.length > 0) throw new UsageError("--all と --sessions は一緒に書けません");
  if (all) return { kind: "all" };
  if (slugs.length > 0) return { kind: "sessions", slugs: [...new Set(slugs)] };
  if (target === "local") return { kind: "all" };
  throw new UsageError("向き先がクラウドなので、--sessions か --all を書いてください（何もしていません）");
}

/** 生成物に無い slug（あれば、何もせずに止める） */
export function unknownSlugs(slugs: readonly string[], known: readonly string[]): string[] {
  const k = new Set(known);
  return slugs.filter((s) => !k.has(s));
}

// ---------------- 生成物どうしを比べる（seed:plan） ----------------

/** キーを並べ替えた JSON（中身が同じなら、並びが違っても同じ文字になる） */
export function stableJson(v: unknown): string {
  if (Array.isArray(v)) return `[${v.map(stableJson).join(",")}]`;
  if (v && typeof v === "object") {
    const o = v as Record<string, unknown>;
    return `{${Object.keys(o)
      .sort()
      .map((k) => `${JSON.stringify(k)}:${stableJson(o[k])}`)
      .join(",")}}`;
  }
  return JSON.stringify(v);
}

export interface PlanSeed {
  sessions: ({ slug: string } & Record<string, unknown>)[];
  tags: ({ label: string } & Record<string, unknown>)[];
  bills: ({ id: string; session_slug: string } & Record<string, unknown>)[];
  generalQuestions: ({ id: string; session_slug: string } & Record<string, unknown>)[];
  committeeReviews: ({ session_slug: string; bill_number: string; committee_name: string } & Record<
    string,
    unknown
  >)[];
}

export interface Plan {
  /** 前に無かった会期（足す） */
  added: string[];
  /** 中身が違う会期（直す）と、違う所 */
  changed: { slug: string; what: string[] }[];
  /** --all で入れ直すしかないわけ（会期が消えた・slug が変わった・タグの中身が変わった・消えた） */
  needAll: string[];
  /** 足したタグ（--sessions で足せる。あるタグは触らない） */
  addedTags: string[];
}

function bySession<T extends { session_slug: string }>(rows: readonly T[], key: (r: T) => string) {
  const m = new Map<string, Map<string, string>>();
  for (const r of rows) {
    if (!m.has(r.session_slug)) m.set(r.session_slug, new Map());
    m.get(r.session_slug)?.set(key(r), stableJson(r));
  }
  return m;
}

function diffMaps(a: Map<string, string> | undefined, b: Map<string, string> | undefined) {
  const x = a ?? new Map<string, string>();
  const y = b ?? new Map<string, string>();
  let added = 0;
  let removed = 0;
  let changed = 0;
  for (const [k, v] of y) {
    if (!x.has(k)) added++;
    else if (x.get(k) !== v) changed++;
  }
  for (const k of x.keys()) if (!y.has(k)) removed++;
  return { added, removed, changed };
}

/** 前の生成物（from）と、いまの生成物（to）を比べて、指す会期を出す */
export function planDiff(from: PlanSeed, to: PlanSeed): Plan {
  const plan: Plan = { added: [], changed: [], needAll: [], addedTags: [] };
  const toSlugs = new Set(to.sessions.map((s) => s.slug));
  for (const s of from.sessions) {
    if (!toSlugs.has(s.slug)) plan.needAll.push(`会期 ${s.slug} が、いまの生成物に無い（消えたか、slug が変わった）`);
  }
  const toTags = new Map(to.tags.map((t) => [t.label, stableJson(t)]));
  const fromTags = new Map(from.tags.map((t) => [t.label, stableJson(t)]));
  for (const [label, v] of fromTags) {
    if (!toTags.has(label)) plan.needAll.push(`タグ「${label}」が、いまの生成物に無い`);
    else if (toTags.get(label) !== v) plan.needAll.push(`タグ「${label}」の中身が違う（--sessions はあるタグを触らない）`);
  }
  for (const label of toTags.keys()) if (!fromTags.has(label)) plan.addedTags.push(label);

  const fromSession = new Map(from.sessions.map((s) => [s.slug, stableJson(s)]));
  const tables = [
    ["議案", bySession(from.bills, (r) => r.id), bySession(to.bills, (r) => r.id)],
    ["一般質問", bySession(from.generalQuestions, (r) => r.id), bySession(to.generalQuestions, (r) => r.id)],
    [
      "委員会の審査",
      bySession(from.committeeReviews, (r) => `${r.bill_number}|${r.committee_name}`),
      bySession(to.committeeReviews, (r) => `${r.bill_number}|${r.committee_name}`),
    ],
  ] as const;
  for (const s of to.sessions) {
    if (!fromSession.has(s.slug)) {
      plan.added.push(s.slug);
      continue;
    }
    const what: string[] = [];
    if (fromSession.get(s.slug) !== stableJson(s)) what.push("会期の行（名前・日付など）");
    for (const [name, a, b] of tables) {
      const d = diffMaps(a.get(s.slug), b.get(s.slug));
      const parts = [
        d.changed ? `違う ${d.changed}` : "",
        d.added ? `増えた ${d.added}` : "",
        d.removed ? `減った ${d.removed}` : "",
      ].filter(Boolean);
      if (parts.length) what.push(`${name}（${parts.join("・")}）`);
    }
    if (what.length) plan.changed.push({ slug: s.slug, what });
  }
  return plan;
}

/** 生成物のファイルの文字から、JSON の所を取り出す */
export function parseGenerated(text: string): PlanSeed {
  const begin = "/* BEGIN_JSON */";
  const end = "/* END_JSON */";
  const i = text.indexOf(begin);
  const j = text.indexOf(end);
  if (i < 0 || j < 0) throw new Error("生成物に BEGIN_JSON・END_JSON の印がありません");
  return JSON.parse(text.slice(i + begin.length, j));
}

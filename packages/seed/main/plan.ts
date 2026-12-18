/**
 * どの会期を指して seed すればよいかを出す（高山市版、2026-12-19）
 *
 *   pnpm seed:plan --from <前に本番へ入れたときのコミット>   （コミットは進行メモの「本番の DB に入っている生成物」）
 *   pnpm seed:plan --from <コミット> --to <コミット>          （いまの作業の木の代わりに、別のコミットの生成物と比べる）
 *   pnpm seed:plan --from-file <生成物のファイル>            （コミットに無い生成物と比べる。試し用）
 *
 * 生成物（packages/seed/main/takayama-data.generated.ts）を比べて、中身が違う会期の slug を並べ、
 * 最後に、そのまま打てる `pnpm seed --sessions …` の1行を出す。
 * 会期が消えた・slug が変わった・あるタグの中身が変わったときは、「--all で入れ直す」と出して終わる（終了コード2）。
 * DB は読まない。
 */
import { execFileSync } from "node:child_process";
import { readFileSync } from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { type PlanSeed, parseGenerated, planDiff } from "../shared/cli";

const GENERATED_IN_REPO = "packages/seed/main/takayama-data.generated.ts";
const here = path.dirname(fileURLToPath(import.meta.url));

function arg(name: string): string | undefined {
  const i = process.argv.indexOf(name);
  return i >= 0 ? process.argv[i + 1] : undefined;
}

function fromCommit(commit: string): PlanSeed {
  const text = execFileSync("git", ["show", `${commit}:${GENERATED_IN_REPO}`], {
    cwd: here,
    encoding: "utf8",
    maxBuffer: 512 * 1024 * 1024,
  });
  return parseGenerated(text);
}

function main() {
  const from = arg("--from");
  const fromFile = arg("--from-file");
  const to = arg("--to");
  if (!from && !fromFile) {
    console.error("打ち方：pnpm seed:plan --from <前に本番へ入れたときのコミット> [--to <コミット>]");
    process.exit(1);
  }
  const before = fromFile ? parseGenerated(readFileSync(fromFile, "utf8")) : fromCommit(from as string);
  const after = to ? fromCommit(to) : parseGenerated(readFileSync(path.join(here, "takayama-data.generated.ts"), "utf8"));
  console.log(`比べたもの：${fromFile ?? from} の生成物 → ${to ?? "いまの作業の木"} の生成物`);
  console.log(`  会期 ${before.sessions.length} → ${after.sessions.length}・議案 ${before.bills.length} → ${after.bills.length}・一般質問 ${before.generalQuestions.length} → ${after.generalQuestions.length}・委員会の審査 ${before.committeeReviews.length} → ${after.committeeReviews.length}`);

  const plan = planDiff(before, after);
  if (plan.needAll.length) {
    console.log("⚠ 会期を指して入れる形では直せない違いがあります。--all で入れ直してください：");
    for (const w of plan.needAll) console.log(`  - ${w}`);
    console.log("\npnpm seed --all");
    process.exit(2);
  }
  for (const s of plan.added) console.log(`＋ ${s}（新しい会期）`);
  for (const c of plan.changed) console.log(`△ ${c.slug}：${c.what.join("、")}`);
  if (plan.addedTags.length) console.log(`＋ タグ：${plan.addedTags.join("・")}（--sessions のときに、無いタグとして足す）`);
  const slugs = [...plan.added, ...plan.changed.map((c) => c.slug)];
  if (slugs.length === 0) {
    if (plan.addedTags.length) {
      console.log("\n会期の違いはありません。足したタグだけを入れるなら、どれか1つの会期を --sessions で指してください。");
    } else {
      console.log("\n違う会期はありません（入れ直すものはありません）。");
    }
    return;
  }
  console.log(`\n違う会期 ${slugs.length}：`);
  console.log(`pnpm seed --sessions ${slugs.join(",")}`);
}

main();

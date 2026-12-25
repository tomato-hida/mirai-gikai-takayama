import { readdirSync, readFileSync } from "node:fs";
import path from "node:path";
import { describe, expect, it } from "vitest";
import { getYosanNaviLinks, YOSAN_NAVI_ROWS } from "./yosan-navi-links";

const BASE = "https://tomato-hida.github.io/yosan-navi-takayama/r8";
const SESSION = "reiwa8-03-teireikai";
const DATA_DIR = path.resolve(__dirname, "../../../../../../takayama/data");

/** takayama/data の全会期の議案（会期の slug・番号・件名） */
function loadAllBills() {
  return readdirSync(DATA_DIR)
    .filter((f) => /kai\.json$/.test(f))
    .flatMap((f) => {
      const data = JSON.parse(readFileSync(path.join(DATA_DIR, f), "utf-8"));
      const slug: string = data.session.slug ?? f.replace(/\.json$/, "");
      return data.bills.map((b: { bill_number: string; name: string }) => ({
        slug,
        number: b.bill_number,
        name: b.name,
      }));
    }) as { slug: string; number: string; name: string }[];
}

describe("getYosanNaviLinks", () => {
  it.each([
    ["議第28号", [["町の絵で見る（予算ナビ＠高山市）", "/index.html"]]],
    [
      "議第29号",
      [
        ["国民健康保険の会計を見る（予算ナビ＠高山市）", "/kaikei/kokuho.html"],
        ["市の診療所の会計を見る（予算ナビ＠高山市）", "/kaikei/shinryou.html"],
      ],
    ],
    [
      "議第30号",
      [
        [
          "魚や野菜の市場の会計を見る（予算ナビ＠高山市）",
          "/kaikei/ichiba.html",
        ],
      ],
    ],
    [
      "議第31号",
      [["介護保険の会計を見る（予算ナビ＠高山市）", "/kaikei/kaigo.html"]],
    ],
    [
      "議第32号",
      [
        [
          "スキー場と駐車場の会計を見る（予算ナビ＠高山市）",
          "/kaikei/kankou.html",
        ],
      ],
    ],
    [
      "議第33号",
      [
        [
          "後期高齢者医療の会計を見る（予算ナビ＠高山市）",
          "/kaikei/kouki.html",
        ],
      ],
    ],
    [
      "議第34号",
      [["水道の会計を見る（予算ナビ＠高山市）", "/kaikei/suidou.html"]],
    ],
    [
      "議第35号",
      [["下水道の会計を見る（予算ナビ＠高山市）", "/kaikei/gesuidou.html"]],
    ],
  ])("令和8年度の当初予算の%sに付く", (billNumber, expected) => {
    expect(getYosanNaviLinks(SESSION, billNumber)).toEqual(
      expected.map(([label, p]) => ({ label, href: `${BASE}${p}` }))
    );
  });

  it.each([
    "reiwa7-03-teireikai",
    "reiwa6-03-teireikai",
  ])("同じ番号でも、別の会期（%s）には付かない", (slug) => {
    for (let n = 28; n <= 35; n++) {
      expect(getYosanNaviLinks(slug, `議第${n}号`)).toEqual([]);
    }
  });

  it("同じ会期でも、ほかの議案には付かない", () => {
    expect(getYosanNaviLinks(SESSION, "議第27号")).toEqual([]);
    expect(getYosanNaviLinks(SESSION, "議第36号")).toEqual([]);
    expect(getYosanNaviLinks(SESSION, "議第2号")).toEqual([]);
  });

  it("会期か番号が分からなければ付かない", () => {
    expect(getYosanNaviLinks(undefined, "議第28号")).toEqual([]);
    expect(getYosanNaviLinks(SESSION, null)).toEqual([]);
  });

  it("全会期の議案のうち、付くのは8件で、どれも件名が令和8年度の当初予算", () => {
    const linked = loadAllBills().filter(
      (b) => getYosanNaviLinks(b.slug, b.number).length > 0
    );
    expect(linked.map((b) => [b.slug, b.number, b.name])).toEqual([
      [SESSION, "議第28号", "令和8年度高山市一般会計予算"],
      [SESSION, "議第29号", "令和8年度高山市国民健康保険事業特別会計予算"],
      [SESSION, "議第30号", "令和8年度高山市地方卸売市場事業特別会計予算"],
      [SESSION, "議第31号", "令和8年度高山市介護保険事業特別会計予算"],
      [SESSION, "議第32号", "令和8年度高山市観光施設事業特別会計予算"],
      [SESSION, "議第33号", "令和8年度高山市後期高齢者医療事業特別会計予算"],
      [SESSION, "議第34号", "令和8年度高山市水道事業会計予算"],
      [SESSION, "議第35号", "令和8年度高山市下水道事業会計予算"],
    ]);
  });

  it("表に同じ行が2つ無い", () => {
    const keys = YOSAN_NAVI_ROWS.map(
      (r) => `${r.sessionSlug} ${r.billNumber} ${r.path}`
    );
    expect(new Set(keys).size).toBe(keys.length);
  });
});

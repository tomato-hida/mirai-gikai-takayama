import { describe, expect, it } from "vitest";
import {
  billNumberSortKey,
  compareBillNumberForSessionList,
  sortBillsForSessionList,
} from "./sort-bills-for-session-list";

type B = {
  id: string;
  bill_number: string;
  status_order: number | null;
  published_at: string | null;
};

function bill(
  bill_number: string,
  status_order: number | null = 0,
  published_at: string | null = "2026-06-01T09:00:00+09:00",
  id = `id-${bill_number}`
): B {
  return { id, bill_number, status_order, published_at };
}

const numbers = (bills: B[]) => bills.map((b) => b.bill_number);

describe("billNumberSortKey", () => {
  it("種類の順と、数としての番号に分ける", () => {
    expect(billNumberSortKey("報第3号")).toEqual([0, 3]);
    expect(billNumberSortKey("認第1号")).toEqual([1, 1]);
    expect(billNumberSortKey("議第100号")).toEqual([2, 100]);
    expect(billNumberSortKey("発議第2号")).toEqual([3, 2]);
    expect(billNumberSortKey("請願第1号")).toEqual([4, 1]);
  });

  it("形に合わないもの・知らない種類は、知っている種類のあと", () => {
    expect(billNumberSortKey("陳情第1号")[0]).toBe(5);
    expect(billNumberSortKey("その他")[0]).toBe(5);
  });
});

describe("compareBillNumberForSessionList", () => {
  it("報 → 認 → 議 → 発議 → 請願、番号は数として小さい順", () => {
    const list = [
      "請願第1号",
      "議第100号",
      "発議第1号",
      "議第75号",
      "認第9号",
      "報第14号",
      "議第9号",
      "認第1号",
      "報第2号",
    ];
    expect([...list].sort(compareBillNumberForSessionList)).toEqual([
      "報第2号",
      "報第14号",
      "認第1号",
      "認第9号",
      "議第9号",
      "議第75号",
      "議第100号",
      "発議第1号",
      "請願第1号",
    ]);
  });
});

describe("sortBillsForSessionList", () => {
  it("状態 → 上程日（新しい順）は、DB の並べ方と同じ", () => {
    const sorted = sortBillsForSessionList([
      bill("議第1号", 4, "2026-06-01T09:00:00+09:00"),
      bill("議第2号", 0, "2026-06-01T09:00:00+09:00"),
      bill("議第3号", 0, "2026-06-10T09:00:00+09:00"),
    ]);
    expect(numbers(sorted)).toEqual(["議第3号", "議第2号", "議第1号"]);
  });

  it("同じ状態・同じ上程日の議案は、上程議案一覧の順", () => {
    const sorted = sortBillsForSessionList([
      bill("議第100号"),
      bill("発議第1号"),
      bill("議第75号"),
      bill("報第6号"),
      bill("議第9号"),
    ]);
    expect(numbers(sorted)).toEqual([
      "報第6号",
      "議第9号",
      "議第75号",
      "議第100号",
      "発議第1号",
    ]);
  });

  it("上程日は、時刻の書き方が違っても同じ日なら同じに扱う", () => {
    const sorted = sortBillsForSessionList([
      bill("議第2号", 0, "2026-06-01T00:00:00+00:00"),
      bill("議第1号", 0, "2026-06-01T09:00:00+09:00"),
    ]);
    expect(numbers(sorted)).toEqual(["議第1号", "議第2号"]);
  });

  it("状態の null は最後、上程日の null は先（DB の ASC・DESC と同じ）", () => {
    const sorted = sortBillsForSessionList([
      bill("議第1号", null),
      bill("議第2号", 0, "2026-06-01T09:00:00+09:00"),
      bill("議第3号", 0, null),
    ]);
    expect(numbers(sorted)).toEqual(["議第3号", "議第2号", "議第1号"]);
  });

  it("入ってくる順に関わらず、いつも同じ順になる", () => {
    const list = [
      bill("議第88号"),
      bill("報第18号"),
      bill("議第87号"),
      bill("議第100号"),
      bill("議第90号", 3),
      bill("議第89号", 0, "2026-12-10T09:00:00+09:00"),
    ];
    const expected = numbers(sortBillsForSessionList(list));
    expect(expected).toEqual([
      "議第89号",
      "報第18号",
      "議第87号",
      "議第88号",
      "議第100号",
      "議第90号",
    ]);
    for (const shuffled of [
      [...list].reverse(),
      [list[3], list[0], list[5], list[1], list[4], list[2]],
    ]) {
      expect(numbers(sortBillsForSessionList(shuffled))).toEqual(expected);
    }
  });

  it("もとの配列は変えない", () => {
    const list = [bill("議第2号"), bill("議第1号")];
    sortBillsForSessionList(list);
    expect(numbers(list)).toEqual(["議第2号", "議第1号"]);
  });
});

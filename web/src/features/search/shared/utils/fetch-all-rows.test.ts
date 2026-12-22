import { describe, expect, it, vi } from "vitest";
import { fetchAllRows } from "./fetch-all-rows";

/** 1回に serverMax 行までしか返さない DB のまね */
const table = (size: number, serverMax: number) => {
  const all = Array.from({ length: size }, (_, i) => i);
  return vi.fn(async (from: number, to: number) => ({
    data: all.slice(from, Math.min(to + 1, from + serverMax)),
    error: null,
    count: size,
  }));
};

describe("fetchAllRows", () => {
  it("1回で足りれば、1回だけ取る", async () => {
    const page = table(1000, 1000);
    expect((await fetchAllRows(page)).data).toHaveLength(1000);
    expect(page).toHaveBeenCalledTimes(1);
    const empty = table(0, 1000);
    expect((await fetchAllRows(empty)).data).toEqual([]);
    expect(empty).toHaveBeenCalledTimes(1);
  });

  it("1,000行を超えても、重なりも抜けも無く全部取る", async () => {
    const { data } = await fetchAllRows(table(2345, 1000));
    expect(data).toEqual(Array.from({ length: 2345 }, (_, i) => i));
  });

  it("DB の側の上限が思ったより小さくても、切れない", async () => {
    const { data } = await fetchAllRows(table(1234, 500));
    expect(data).toEqual(Array.from({ length: 1234 }, (_, i) => i));
  });

  it("誤りは、そのまま返す", async () => {
    const error = { code: "42P01" };
    expect(
      await fetchAllRows(async () => ({ data: null, error, count: null }))
    ).toEqual({ data: [], error });
  });

  it("全部取れないときは、黙って切らずに投げる", async () => {
    await expect(
      fetchAllRows(async () => ({ data: [], error: null, count: 3 }))
    ).rejects.toThrow("cut off");
    await expect(
      fetchAllRows(async () => ({ data: [1], error: null, count: null }))
    ).rejects.toThrow("count");
  });
});

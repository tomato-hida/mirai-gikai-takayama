import { describe, expect, it } from "vitest";
import { planMenuSessions, planSessionBar } from "./session-bar-plan";

describe("planSessionBar", () => {
  // [会期の数, pc:, pcm:, pcl:]（それぞれ [横に並べる数, ほか○件]）
  const cases: [
    number,
    [number, number],
    [number, number],
    [number, number],
  ][] = [
    [0, [0, 0], [0, 0], [0, 0]],
    [2, [2, 0], [2, 0], [2, 0]],
    // pc: は残り1件なら並べる
    [3, [3, 0], [3, 0], [3, 0]],
    // pcm: は残り1件なら並べる
    [4, [2, 2], [4, 0], [4, 0]],
    // pcl: は残り1件でも「ほか1件」（5件は 1400px で入らない）
    [5, [2, 3], [3, 2], [4, 1]],
    [6, [2, 4], [3, 3], [4, 2]],
    [10, [2, 8], [3, 7], [4, 6]],
  ];

  it.each(cases)("会期 %i 件", (total, pc, pcm, pcl) => {
    expect(planSessionBar(total, "pc")).toEqual({ shown: pc[0], rest: pc[1] });
    expect(planSessionBar(total, "pcm")).toEqual({
      shown: pcm[0],
      rest: pcm[1],
    });
    expect(planSessionBar(total, "pcl")).toEqual({
      shown: pcl[0],
      rest: pcl[1],
    });
  });

  it("負の数は0件として扱う", () => {
    expect(planSessionBar(-1, "pc")).toEqual({ shown: 0, rest: 0 });
  });
});

describe("planMenuSessions", () => {
  it.each([
    [0, 0, 0],
    [2, 2, 0],
    [3, 3, 0],
    [4, 3, 1],
    [10, 3, 7],
  ])("会期 %i 件 → %i 件を並べ、ほか %i 件", (total, shown, rest) => {
    expect(planMenuSessions(total)).toEqual({ shown, rest });
  });
});

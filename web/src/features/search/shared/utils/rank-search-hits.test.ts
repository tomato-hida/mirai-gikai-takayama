import { describe, expect, it } from "vitest";
import {
  type BillHit,
  pickInOrder,
  type QuestionHit,
  rankBillHits,
  rankQuestionHits,
} from "./rank-search-hits";

const NEW = "2026-12-01";
const OLD = "2023-06-01";

const bill = (
  id: string,
  billNumber = "",
  sessionStartDate: string | null = NEW
): BillHit => ({ id, billNumber, sessionStartDate });

const ids = (hits: { id: string }[]) => hits.map((h) => h.id);

describe("rankBillHits（1つの言葉）", () => {
  it("見出し・件名などで当たった古い会期の議案を、審査の文でだけ当たった新しい会期の議案より前に出す", () => {
    const term = {
      main: [bill("old", "議第1号", OLD)],
      reviews: [bill("new", "議第2号", NEW)],
    };
    expect(ids(rankBillHits([term], "道路"))).toEqual(["old", "new"]);
  });

  it("同じ議案は1件にまとめ、両方で当たったものは見出しなどの側に入れる", () => {
    const term = {
      main: [bill("1", "議第1号"), bill("1", "議第1号")],
      reviews: [bill("1", "議第1号"), bill("2", "議第2号")],
    };
    expect(ids(rankBillHits([term], "道路"))).toEqual(["1", "2"]);
  });

  it("会期の新しい順 → 議案番号の順 → id。渡された順によらない", () => {
    const main = [
      bill("z", "議第100号"),
      bill("none", "議第1号", null),
      bill("old", "議第1号", OLD),
      bill("b", "議第9号"),
      bill("a", "議第9号"),
      bill("hou", "報第3号"),
    ];
    const expected = ["hou", "a", "b", "z", "old", "none"];
    expect(ids(rankBillHits([{ main, reviews: [] }], "x"))).toEqual(expected);
    expect(
      ids(rankBillHits([{ main: [...main].reverse(), reviews: [] }], "x"))
    ).toEqual(expected);
  });

  it("議案番号の完全一致を先頭にする（全角の数字・前後の空白は区別しない。一部の一致は動かさない）", () => {
    const main = [
      bill("a", "議第5号"),
      bill("b", "議第75号", OLD),
      bill("c", "議第75号"),
    ];
    expect(ids(rankBillHits([{ main, reviews: [] }], " 議第７５号 "))).toEqual([
      "c",
      "b",
      "a",
    ]);
    expect(ids(rankBillHits([{ main, reviews: [] }], "議第7"))).toEqual([
      "a",
      "c",
      "b",
    ]);
  });

  it("審査の文でだけ当たっても、番号の完全一致なら先頭。空の番号は一致にしない", () => {
    const term = {
      main: [bill("1", "議第1号"), bill("empty", "")],
      reviews: [bill("6", "議第6号")],
    };
    expect(ids(rankBillHits([term], "議第6号"))[0]).toBe("6");
    expect(ids(rankBillHits([term], ""))[0]).toBe("1");
  });

  it("件数は切らない", () => {
    const main = Array.from({ length: 137 }, (_, i) =>
      bill(String(i), `議第${i + 1}号`)
    );
    expect(rankBillHits([{ main, reviews: [] }], "x")).toHaveLength(137);
  });
});

describe("rankBillHits（2つ以上の言葉）", () => {
  const kosodate = {
    main: [bill("both", "議第3号", OLD), bill("split", "議第1号")],
    reviews: [bill("onlyA", "議第4号")],
  };
  const shien = {
    main: [bill("both", "議第3号", OLD), bill("onlyB", "議第5号")],
    reviews: [bill("split", "議第1号")],
  };

  it("全部の言葉が当たった議案だけを出す（言葉ごとに別の欄でもよい）", () => {
    expect(ids(rankBillHits([kosodate, shien], "子育て 支援")).sort()).toEqual([
      "both",
      "split",
    ]);
  });

  it("1つでも審査の文でだけ当たった言葉があれば、後ろに回す", () => {
    expect(ids(rankBillHits([kosodate, shien], "子育て 支援"))).toEqual([
      "both",
      "split",
    ]);
  });

  it("言葉の順を変えても、同じ並び", () => {
    expect(rankBillHits([shien, kosodate], "支援 子育て")).toEqual(
      rankBillHits([kosodate, shien], "子育て 支援")
    );
  });

  it("番号の完全一致は、打った言葉の全体で比べる", () => {
    const number = {
      main: [bill("n", "議第3号", OLD), bill("m", "議第30号")],
      reviews: [],
    };
    const word = { main: number.main, reviews: [] };
    expect(ids(rankBillHits([number, word], "議第3号 道路"))).toEqual([
      "m",
      "n",
    ]);
  });

  it("言葉が無ければ空", () => {
    expect(rankBillHits([], "")).toEqual([]);
  });
});

describe("rankQuestionHits", () => {
  it("会期の新しい順 → 日 → その日の順番 → id。もとの配列は変えない", () => {
    const q = (
      id: string,
      sessionStartDate: string,
      sessionDay: number,
      questionOrder: number
    ): QuestionHit => ({ id, sessionStartDate, sessionDay, questionOrder });
    const hits = [
      q("old", OLD, 1, 1),
      q("d2", NEW, 2, 1),
      q("d1-10", NEW, 1, 10),
      q("d1-2b", NEW, 1, 2),
      q("d1-2a", NEW, 1, 2),
    ];
    expect(ids(rankQuestionHits(hits))).toEqual([
      "d1-2a",
      "d1-2b",
      "d1-10",
      "d2",
      "old",
    ]);
    expect(hits[0].id).toBe("old");
  });
});

describe("pickInOrder", () => {
  it("id の並びのとおりに並べ、取れなかった id は飛ばす", () => {
    expect(
      pickInOrder(["c", "a", "x"], [{ id: "a" }, { id: "b" }, { id: "c" }])
    ).toEqual([{ id: "c" }, { id: "a" }]);
  });
});

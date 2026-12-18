import { describe, expect, it } from "vitest";
import { takayamaSeed } from "../main/takayama-data.generated";
import { ID_NAMESPACE, reviewIdOf, sessionIdOf, tagIdOf, uuidV5 } from "./ids";

describe("uuidV5", () => {
  it("Python の uuid.uuid5 と同じ値になる（convert_sessions.py の ID_NAMESPACE）", () => {
    // python -c "import uuid; print(uuid.uuid5(uuid.UUID('07f0…'), 'bill:reiwa5-05-rinjikai:報第3号'))"
    expect(uuidV5("bill:reiwa5-05-rinjikai:報第3号")).toBe("31370504-adc8-5220-b7cc-950eb8573e98");
    expect(sessionIdOf("reiwa5-05-rinjikai")).toBe("6bd260a6-0fef-56ed-82f7-d64476509fba");
    expect(tagIdOf("条例")).toBe("62639a9d-1203-5d59-ae54-3908feebdeb8");
    expect(ID_NAMESPACE).toBe("07f0ced4-7b34-445a-9221-e8f80482045e");
  });

  it("生成物の議案の id（convert_sessions.py の stable_id）を、同じ作り方で作り直せる", () => {
    for (const b of takayamaSeed.bills) {
      expect(uuidV5(`bill:${b.session_slug}:${b.bill_number}`)).toBe(b.id);
    }
  });

  it("版と変種の印（v5・RFC 4122）", () => {
    expect(uuidV5("x")).toMatch(/^[0-9a-f]{8}-[0-9a-f]{4}-5[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/);
  });
});

describe("reviewIdOf", () => {
  it("(議案の id, 委員会の名前) で決まる。どちらかが違えば違う", () => {
    const a = reviewIdOf("31370504-adc8-5220-b7cc-950eb8573e98", "総務環境委員会");
    expect(reviewIdOf("31370504-adc8-5220-b7cc-950eb8573e98", "総務環境委員会")).toBe(a);
    expect(reviewIdOf("31370504-adc8-5220-b7cc-950eb8573e98", "産業建設委員会")).not.toBe(a);
    expect(reviewIdOf("599d93e9-5b8b-5393-bd0d-a84a5a0ee6c3", "総務環境委員会")).not.toBe(a);
  });

  it("いまの生成物の委員会の審査で、重なりが無い", () => {
    const billIdByKey = new Map(takayamaSeed.bills.map((b) => [`${b.session_slug}|${b.bill_number}`, b.id]));
    const ids = takayamaSeed.committeeReviews.map((r) =>
      reviewIdOf(billIdByKey.get(`${r.session_slug}|${r.bill_number}`) as string, r.committee_name)
    );
    expect(new Set(ids).size).toBe(ids.length);
  });
});

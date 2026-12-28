import { describe, expect, it } from "vitest";
import {
  buildMobileNavItems,
  buildPcNavItems,
  isNavItemActive,
} from "./nav-items";

describe("buildPcNavItems", () => {
  it("全パーツ有効時は首長役職付きの7項目を返す（高山市版：議員・市長の答弁を含む）", () => {
    const items = buildPcNavItems(
      {
        bills: true,
        generalQuestions: true,
        committeeMinutes: true,
        pressConferences: true,
        search: true,
      },
      "町長"
    );
    expect(items.map((i) => i.label)).toEqual([
      "ホーム",
      "一般質問",
      "委員会",
      "議案",
      "議員",
      "市長の答弁",
      "町長会見",
    ]);
  });

  it("無効なパーツを除外する", () => {
    const items = buildPcNavItems(
      {
        bills: false,
        generalQuestions: true,
        committeeMinutes: false,
        pressConferences: false,
        search: true,
      },
      "町長"
    );
    expect(items.map((i) => i.label)).toEqual([
      "ホーム",
      "一般質問",
      "定例会",
      "議員",
    ]);
  });
});

describe("buildMobileNavItems", () => {
  it("有効パーツに応じて最大5枠を返す", () => {
    const all = buildMobileNavItems({
      bills: true,
      generalQuestions: true,
      committeeMinutes: true,
      pressConferences: true,
      search: true,
    });
    expect(all.map((i) => i.label)).toEqual([
      "ホーム",
      "会見",
      "委員会",
      "定例会",
      "さがす",
    ]);

    const minimal = buildMobileNavItems({
      bills: true,
      generalQuestions: true,
      committeeMinutes: false,
      pressConferences: false,
      search: true,
    });
    expect(minimal.map((i) => i.label)).toEqual(["ホーム", "定例会", "さがす"]);
  });
});

describe("isNavItemActive", () => {
  it("/sessions/[slug]/questions は質問タブが現在地になり議案タブは非アクティブになる", () => {
    const items = buildPcNavItems(
      {
        bills: true,
        generalQuestions: true,
        committeeMinutes: true,
        pressConferences: true,
        search: true,
      },
      "市長"
    );
    const questions = items.find((i) => i.label === "一般質問");
    const bills = items.find((i) => i.label === "議案");
    expect(bills?.href).toBe("/bills");
    expect(
      questions && isNavItemActive(questions, "/sessions/r8-09/questions")
    ).toBe(true);
    expect(bills && isNavItemActive(bills, "/sessions/r8-09/questions")).toBe(
      false
    );
    expect(bills && isNavItemActive(bills, "/sessions")).toBe(false);
    expect(bills && isNavItemActive(bills, "/bills")).toBe(true);
    expect(bills && isNavItemActive(bills, "/sessions/r8-09/bills")).toBe(true);
    expect(bills && isNavItemActive(bills, "/bills/bill-1")).toBe(true);
    expect(bills && isNavItemActive(bills, "/bills/bill-1/opinions")).toBe(
      true
    );
  });
});

describe("buildPcNavItems（高山市版: 委員会）", () => {
  const features = {
    bills: true,
    generalQuestions: true,
    committeeMinutes: false,
    pressConferences: false,
    search: true,
  };

  it("委員会の審査があれば、議案のあとに「委員会」（先は /committee-reviews）", () => {
    const items = buildPcNavItems(features, "市長", {
      hasCommitteeReviews: true,
    });
    expect(items.map((i) => i.label)).toEqual([
      "ホーム",
      "一般質問",
      "議案",
      "委員会",
      "議員",
      "市長の答弁",
    ]);
    const committee = items.find((i) => i.label === "委員会");
    expect(committee?.href).toBe("/committee-reviews");
    expect(
      committee &&
        isNavItemActive(
          committee,
          "/sessions/reiwa8-03-teireikai/committee-reviews"
        )
    ).toBe(true);
    const bills = items.find((i) => i.label === "議案");
    expect(
      bills &&
        isNavItemActive(
          bills,
          "/sessions/reiwa8-03-teireikai/committee-reviews"
        )
    ).toBe(false);
  });

  it("委員会の審査が1件も無ければ「委員会」を出さない", () => {
    expect(buildPcNavItems(features, "市長").map((i) => i.label)).toEqual([
      "ホーム",
      "一般質問",
      "議案",
      "議員",
      "市長の答弁",
    ]);
    expect(
      buildPcNavItems(features, "市長", { hasCommitteeReviews: false }).map(
        (i) => i.label
      )
    ).toEqual(["ホーム", "一般質問", "議案", "議員", "市長の答弁"]);
  });
});

describe("buildPcNavItems（高山市版: 議員）", () => {
  const features = {
    bills: true,
    generalQuestions: true,
    committeeMinutes: false,
    pressConferences: false,
    search: true,
  };

  it("委員会のあとに「議員」（先は /members）。議員のページでも選ばれた形", () => {
    const items = buildPcNavItems(features, "市長", {
      hasCommitteeReviews: true,
    });
    const member = items.find((i) => i.label === "議員");
    expect(items.map((i) => i.label).slice(-3)).toEqual([
      "委員会",
      "議員",
      "市長の答弁",
    ]);
    // 市長の答弁（2026-12-29）：先は /mayor。会期のページでも選ばれた形。議員とは取り違えない
    const mayor = items.find((i) => i.label === "市長の答弁");
    expect(mayor?.href).toBe("/mayor");
    expect(mayor && isNavItemActive(mayor, "/mayor/reiwa8-09-teireikai")).toBe(
      true
    );
    expect(mayor && isNavItemActive(mayor, "/members")).toBe(false);
    expect(member?.href).toBe("/members");
    expect(member && isNavItemActive(member, "/members")).toBe(true);
    expect(
      member &&
        isNavItemActive(member, `/members/${encodeURIComponent("倉田博之")}`)
    ).toBe(true);
    expect(member && isNavItemActive(member, "/bills")).toBe(false);
  });

  it("議案も一般質問も切ってあるときは出さない", () => {
    expect(
      buildPcNavItems({
        ...features,
        bills: false,
        generalQuestions: false,
      }).map((i) => i.label)
    ).toEqual(["ホーム"]);
  });
});

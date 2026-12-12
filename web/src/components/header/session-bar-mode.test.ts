import { describe, expect, it } from "vitest";
import {
  filterSessionsWithQuestions,
  getSessionBarMode,
  selectSessionBar,
} from "./session-bar-mode";

describe("getSessionBarMode", () => {
  it.each([
    "/sessions/reiwa8-12-teireikai/questions",
    "/sessions/reiwa8-09-teireikai/questions",
    "/sessions/reiwa8-09-teireikai/questions/",
    "/questions",
    "/questions/00000000-0000-0000-0000-000000000001",
  ])("一般質問のページ %s は一般質問の段", (pathname) => {
    expect(getSessionBarMode(pathname)).toBe("questions");
  });

  it.each([
    "/",
    "/bills",
    "/bills/abc",
    "/sessions",
    "/sessions/reiwa8-09-teireikai/bills",
    "/search",
    "/for-ai-readers",
    // 似ているが一般質問のページではない
    "/questionsx",
    "/sessions/questions",
    "/sessions/reiwa8-09-teireikai/questionsx",
  ])("それ以外のページ %s は議案の段", (pathname) => {
    expect(getSessionBarMode(pathname)).toBe("bills");
  });
});

describe("selectSessionBar", () => {
  // 新しい順
  const sessions = [
    { id: "dec", name: "12月" },
    { id: "sep", name: "9月" },
    { id: "jun", name: "6月" },
    { id: "may", name: "5月臨時会" },
    { id: "jan", name: "1月臨時会" },
  ];
  const questionIds = ["sep", "dec"];

  it("一般質問のページでは、一般質問が入っている会期だけを新しい順に", () => {
    expect(
      selectSessionBar("/sessions/sep/questions", sessions, questionIds)
    ).toEqual({ mode: "questions", sessions: [sessions[0], sessions[1]] });
  });

  it("質問の詳細でも一般質問の段", () => {
    expect(selectSessionBar("/questions/x", sessions, questionIds).mode).toBe(
      "questions"
    );
  });

  it("それ以外のページでは議案の段で全部の会期", () => {
    expect(selectSessionBar("/", sessions, questionIds)).toEqual({
      mode: "bills",
      sessions,
    });
    expect(
      selectSessionBar("/sessions/sep/bills", sessions, questionIds).mode
    ).toBe("bills");
  });

  it("一般質問が入っている会期が無ければ議案の段に戻す", () => {
    expect(selectSessionBar("/sessions/sep/questions", sessions, [])).toEqual({
      mode: "bills",
      sessions,
    });
  });

  it("一般質問の機能を切っているときは議案の段", () => {
    expect(
      selectSessionBar("/sessions/sep/questions", sessions, questionIds, false)
        .mode
    ).toBe("bills");
  });
});

describe("filterSessionsWithQuestions", () => {
  it("渡された順のまま、該当する会期だけ", () => {
    const sessions = [{ id: "a" }, { id: "b" }, { id: "c" }];
    expect(filterSessionsWithQuestions(sessions, ["c", "a", "zz"])).toEqual([
      { id: "a" },
      { id: "c" },
    ]);
  });
});

describe("selectSessionBar（高山市版: 委員会の段）", () => {
  const sessions = [
    { id: "dec", name: "12月" },
    { id: "sep", name: "9月" },
    { id: "jun", name: "6月" },
    { id: "mar", name: "3月" },
  ];
  const questionIds = ["dec", "sep", "jun", "mar"];
  const committeeIds = ["mar"];

  it("委員会の一覧のページでは、委員会の審査が入っている会期だけ", () => {
    expect(getSessionBarMode("/sessions/mar/committee-reviews")).toBe(
      "committees"
    );
    expect(
      selectSessionBar(
        "/sessions/mar/committee-reviews",
        sessions,
        questionIds,
        true,
        committeeIds
      )
    ).toEqual({ mode: "committees", sessions: [sessions[3]] });
  });

  it("入口（/committee-reviews）も委員会の段", () => {
    expect(
      selectSessionBar(
        "/committee-reviews",
        sessions,
        questionIds,
        true,
        committeeIds
      ).mode
    ).toBe("committees");
  });

  it("議案の詳細ページは、委員会の審査があっても議案の段", () => {
    expect(
      selectSessionBar("/bills/x", sessions, questionIds, true, committeeIds)
    ).toEqual({ mode: "bills", sessions });
  });

  it("委員会の審査が入っている会期が無ければ議案の段に戻す", () => {
    expect(
      selectSessionBar(
        "/sessions/mar/committee-reviews",
        sessions,
        questionIds,
        true,
        []
      )
    ).toEqual({ mode: "bills", sessions });
  });
});

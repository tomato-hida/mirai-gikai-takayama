/**
 * 高山市版: DB を読めないとき、ヘッダーは会期の並びなしで出て、落ちない（2026-12-19。運用 第2段階）
 */
import { DbReadError } from "@mirai-gikai/supabase";
import { describe, expect, it, vi } from "vitest";

const unreadable = () =>
  Promise.reject(new DbReadError("council_sessions", 0, "", "fetch failed"));

vi.mock(
  "@/features/bill-difficulty/server/loaders/get-difficulty-level",
  () => ({ getDifficultyLevel: async () => "normal" })
);
vi.mock(
  "@/features/council-sessions/server/loaders/get-all-council-sessions",
  () => ({ getAllCouncilSessions: vi.fn(unreadable) })
);
vi.mock(
  "@/features/general-questions/server/loaders/get-session-ids-with-questions",
  () => ({ getSessionIdsWithQuestions: vi.fn(unreadable) })
);
vi.mock(
  "@/features/bill-committee-review/server/loaders/get-session-ids-with-committee-reviews",
  () => ({ getSessionIdsWithCommitteeReviews: vi.fn(unreadable) })
);
vi.mock("./header-client", () => ({ HeaderClient: () => null }));

describe("Header", () => {
  it("読めなければ、並びを空にして出す（投げない）", async () => {
    vi.spyOn(console, "error").mockImplementation(() => {});
    const { Header } = await import("./index");
    const el = await Header();
    expect(el.props).toMatchObject({
      difficultyLevel: "normal",
      sessions: [],
      questionSessionIds: [],
      committeeSessionIds: [],
    });
  });
});

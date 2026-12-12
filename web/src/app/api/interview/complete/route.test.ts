import { beforeEach, describe, expect, it, vi } from "vitest";

const features = vi.hoisted(() => ({ aiInterview: false }));
const verifySessionOwnership = vi.hoisted(() => vi.fn());
const completeInterviewSession = vi.hoisted(() => vi.fn());

vi.mock("@/config/site.config", () => ({ siteConfig: { features } }));
vi.mock(
  "@/features/interview-report/server/repositories/interview-report-repository",
  () => ({ updateReportPublicSetting: vi.fn() })
);
vi.mock(
  "@/features/interview-session/server/services/complete-interview-session",
  () => ({ completeInterviewSession })
);
vi.mock(
  "@/features/interview-session/server/utils/verify-session-ownership",
  () => ({ verifySessionOwnership })
);

import { POST } from "./route";

function makeRequest() {
  return new Request("http://localhost/api/interview/complete", {
    method: "POST",
    body: JSON.stringify({ sessionId: "session-1" }),
  });
}

describe("POST /api/interview/complete", () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  it("features.aiInterview が false なら 404 を返し、持ち主の確認も完了処理も呼ばない", async () => {
    features.aiInterview = false;
    const res = await POST(makeRequest());
    expect(res.status).toBe(404);
    expect(verifySessionOwnership).not.toHaveBeenCalled();
    expect(completeInterviewSession).not.toHaveBeenCalled();
  });

  it("features.aiInterview が true なら、これまでどおり持ち主を確かめる", async () => {
    features.aiInterview = true;
    verifySessionOwnership.mockResolvedValue({
      authorized: false,
      error: "Forbidden",
    });
    const res = await POST(makeRequest());
    expect(res.status).toBe(403);
    expect(verifySessionOwnership).toHaveBeenCalledTimes(1);
  });
});

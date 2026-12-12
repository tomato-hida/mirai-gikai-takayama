import { beforeEach, describe, expect, it, vi } from "vitest";

const features = vi.hoisted(() => ({ aiInterview: false }));
const getChatSupabaseUser = vi.hoisted(() => vi.fn());
const handleInterviewChatRequest = vi.hoisted(() => vi.fn());

vi.mock("@/config/site.config", () => ({ siteConfig: { features } }));
vi.mock("@/features/chat/server/utils/supabase-server", () => ({
  getChatSupabaseUser,
}));
vi.mock("@/features/chat/server/services/system-cost-guard", () => ({
  checkSystemDailyCostLimit: vi.fn(),
  checkSystemMonthlyCostLimit: vi.fn(),
}));
vi.mock("@/features/chat/server/utils/chat-error-response", () => ({
  chatErrorToResponse: vi.fn(),
}));
vi.mock(
  "@/features/interview-session/server/services/handle-interview-chat-request",
  () => ({ handleInterviewChatRequest })
);
vi.mock("@/lib/telemetry/register", () => ({
  registerNodeTelemetry: vi.fn(),
}));

import { POST } from "./route";

function makeRequest() {
  return new Request("http://localhost/api/interview/chat", {
    method: "POST",
    body: JSON.stringify({ messages: [], billId: "bill-1" }),
  });
}

describe("POST /api/interview/chat", () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  it("features.aiInterview が false なら 404 を返し、ログイン確認もインタビューも呼ばない", async () => {
    features.aiInterview = false;
    const res = await POST(makeRequest());
    expect(res.status).toBe(404);
    expect(getChatSupabaseUser).not.toHaveBeenCalled();
    expect(handleInterviewChatRequest).not.toHaveBeenCalled();
  });

  it("features.aiInterview が true なら、これまでどおり匿名ログインを確かめる", async () => {
    features.aiInterview = true;
    getChatSupabaseUser.mockResolvedValue({
      data: { user: null },
      error: null,
    });
    const res = await POST(makeRequest());
    expect(res.status).toBe(401);
    expect(getChatSupabaseUser).toHaveBeenCalledTimes(1);
  });
});

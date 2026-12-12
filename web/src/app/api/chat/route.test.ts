import { beforeEach, describe, expect, it, vi } from "vitest";

const features = vi.hoisted(() => ({ aiChat: false }));
const getChatSupabaseUser = vi.hoisted(() => vi.fn());
const handleChatRequest = vi.hoisted(() => vi.fn());

vi.mock("@/config/site.config", () => ({ siteConfig: { features } }));
vi.mock("@/features/chat/server/utils/supabase-server", () => ({
  getChatSupabaseUser,
}));
vi.mock("@/features/chat/server/services/handle-chat-request", () => ({
  handleChatRequest,
}));
vi.mock("@/features/chat/server/utils/chat-error-response", () => ({
  chatErrorToResponse: vi.fn(),
}));
vi.mock("@/lib/telemetry/register", () => ({
  registerNodeTelemetry: vi.fn(),
}));

import { POST } from "./route";

function makeRequest() {
  return new Request("http://localhost/api/chat", {
    method: "POST",
    body: JSON.stringify({ messages: [] }),
  });
}

describe("POST /api/chat", () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  it("features.aiChat が false なら 404 を返し、ログイン確認もチャットも呼ばない", async () => {
    features.aiChat = false;
    const res = await POST(makeRequest());
    expect(res.status).toBe(404);
    expect(getChatSupabaseUser).not.toHaveBeenCalled();
    expect(handleChatRequest).not.toHaveBeenCalled();
  });

  it("features.aiChat が true なら、これまでどおり匿名ログインを確かめる", async () => {
    features.aiChat = true;
    getChatSupabaseUser.mockResolvedValue({
      data: { user: null },
      error: null,
    });
    const res = await POST(makeRequest());
    expect(res.status).toBe(401);
    expect(getChatSupabaseUser).toHaveBeenCalledTimes(1);
  });
});

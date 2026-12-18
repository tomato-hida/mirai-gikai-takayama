import { DbReadError } from "@mirai-gikai/supabase";
import { describe, expect, it, vi } from "vitest";
import { readOrFallback } from "./read-or-fallback";

describe("readOrFallback", () => {
  it("読めたら、その結果", async () => {
    expect(await readOrFallback(Promise.resolve([1]), [], "t")).toEqual([1]);
  });

  it("DbReadError なら、代わりのもの", async () => {
    vi.spyOn(console, "error").mockImplementation(() => {});
    const read = Promise.reject(new DbReadError("council_sessions", 0, "", ""));
    expect(await readOrFallback(read, [], "t")).toEqual([]);
  });

  it("ほかの誤り（作りの誤り）は、そのまま投げる", async () => {
    await expect(
      readOrFallback(Promise.reject(new TypeError("bug")), [], "t")
    ).rejects.toThrow("bug");
  });
});

// @vitest-environment jsdom
import { render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import type { BillWithContent } from "../../../shared/types";

// 機能の切り替えをテストの中で変えられるよう、features だけ書き換えられる写しにする
vi.mock("@/config/site.config", async (importOriginal) => {
  const actual = await importOriginal<typeof import("@/config/site.config")>();
  return {
    siteConfig: {
      ...actual.siteConfig,
      features: { ...actual.siteConfig.features },
    },
  };
});

import { siteConfig } from "@/config/site.config";
import { BillCard } from "./bill-card";

const bill = {
  id: "bill-1",
  name: "議第1号",
  bill_number: "議第1号",
  status: "approved",
  published_at: "2026-12-01T00:00:00Z",
  is_featured: false,
  thumbnail_url: null,
  tags: [],
  bill_content: { title: "テストの議案", summary: "要約" },
  hasPublicInterview: true,
} as unknown as BillWithContent;

describe("BillCard の「AIインタビュー受付中」", () => {
  const setAiInterview = (value: boolean) => {
    (siteConfig.features as { aiInterview: boolean }).aiInterview = value;
  };

  afterEach(() => {
    setAiInterview(false);
  });

  it("features.aiInterview が false なら、インタビュー設定があっても出さない", () => {
    setAiInterview(false);
    render(<BillCard bill={bill} />);
    expect(screen.queryByText("AIインタビュー受付中")).toBeNull();
  });

  it("features.aiInterview が true なら出す", () => {
    setAiInterview(true);
    render(<BillCard bill={bill} />);
    expect(screen.getByText("AIインタビュー受付中")).toBeTruthy();
  });
});

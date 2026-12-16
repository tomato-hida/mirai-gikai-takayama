// @vitest-environment jsdom
import { cleanup, render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";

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

vi.mock("@/lib/env", () => ({ env: { webUrl: "http://localhost:3002" } }));

import { siteConfig } from "@/config/site.config";
import { routes } from "@/lib/routes";
import { Hero } from "./hero";

const LINE1 =
  "プレオープン中です。いまの議員の任期（令和5年5月〜）の分を、新しい会期から順に載せています。";
const LINE2 = "いま入っている会期は「会期の一覧」で見られます。";

const setPreOpenNotice = (value: boolean) => {
  (siteConfig.features as { preOpenNotice: boolean }).preOpenNotice = value;
};

describe("Hero のプレオープンのお知らせ", () => {
  afterEach(() => {
    cleanup();
    setPreOpenNotice(true);
  });

  it("features.preOpenNotice が true のとき、2行を出し、「会期の一覧」の4文字だけをリンクにする", () => {
    setPreOpenNotice(true);
    render(<Hero />);
    const notice = screen.getByTestId("pre-open-notice");
    expect(notice.textContent).toBe(`${LINE1}${LINE2}`);
    expect(notice.querySelectorAll("br")).toHaveLength(1);
    const links = notice.querySelectorAll("a");
    expect(links).toHaveLength(1);
    expect(links[0].textContent).toBe("会期の一覧");
    expect(links[0].getAttribute("href")).toBe(routes.sessions());
  });

  it("features.preOpenNotice が false のとき、出さない", () => {
    setPreOpenNotice(false);
    const { container } = render(<Hero />);
    expect(screen.queryByTestId("pre-open-notice")).toBeNull();
    expect(container.textContent).not.toContain("プレオープン中です");
    expect(container.textContent).toContain("このサイトの使い方");
  });
});

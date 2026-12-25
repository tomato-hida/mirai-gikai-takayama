// @vitest-environment jsdom
import "@testing-library/jest-dom/vitest";
import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { getYosanNaviLinks } from "../../../shared/utils/yosan-navi-links";
import { YosanNaviSection } from "./yosan-navi-section";

describe("YosanNaviSection", () => {
  it("見出し・リンク・運営者の断りを出し、リンクは新しいタブで開く", () => {
    render(
      <YosanNaviSection
        links={getYosanNaviLinks("reiwa8-03-teireikai", "議第29号")}
      />
    );
    expect(
      screen.getByRole("heading", { name: "この予算の中身を見る" })
    ).toBeInTheDocument();
    const links = screen.getAllByRole("link");
    expect(links.map((a) => a.textContent)).toEqual([
      "国民健康保険の会計を見る（予算ナビ＠高山市）",
      "市の診療所の会計を見る（予算ナビ＠高山市）",
    ]);
    for (const a of links) {
      expect(a).toHaveAttribute("target", "_blank");
      expect(a).toHaveAttribute("rel", "noopener noreferrer");
    }
    expect(
      screen.getByText(
        "予算ナビ＠高山市は、このサイトと同じ運営者が、市の予算書や事業シートをもとに作ったサイトです。"
      )
    ).toBeInTheDocument();
  });

  it("リンクが無ければ何も出さない", () => {
    const { container } = render(<YosanNaviSection links={[]} />);
    expect(container).toBeEmptyDOMElement();
  });
});

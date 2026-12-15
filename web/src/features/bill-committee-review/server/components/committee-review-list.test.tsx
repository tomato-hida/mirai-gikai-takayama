// @vitest-environment jsdom
import "@testing-library/jest-dom/vitest";
import { render } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import type { CommitteeReviewListGroup } from "../../shared/types";
import { CommitteeReviewList } from "./committee-review-list";

function group(summaryParts: string[]): CommitteeReviewListGroup {
  return {
    committeeName: "予算決算特別委員会",
    billCount: 0,
    exchangeTotal: 0,
    summaryLine: summaryParts.join("　"),
    summaryParts,
    rows: [],
  };
}

function summaryOf(container: HTMLElement): HTMLElement {
  return container.querySelector(
    'section[aria-label="予算決算特別委員会"] > p'
  ) as HTMLElement;
}

describe("CommitteeReviewList の見出しの下の1行", () => {
  it("日付が1つのかたまりは、これまでどおり1つの折らないかたまり", () => {
    const { container } = render(
      <CommitteeReviewList
        groups={[group(["審査：令和8年6月19日", "1件・9問"])]}
      />
    );
    const p = summaryOf(container);
    expect(p.textContent).toBe("審査：令和8年6月19日　1件・9問");
    expect([...p.children].map((c) => [c.className, c.textContent])).toEqual([
      ["whitespace-nowrap", "審査：令和8年6月19日"],
      ["whitespace-nowrap", "1件・9問"],
    ]);
  });

  it("日付が3つのかたまりは、日付ごとに折らず、「、」の後ろでだけ折れる（3月の予算決算特別委員会）", () => {
    const { container } = render(
      <CommitteeReviewList
        groups={[
          group([
            "審査：令和8年3月16日、令和8年3月17日、令和8年3月18日",
            "12件・506問",
          ]),
        ]}
      />
    );
    const p = summaryOf(container);
    expect(p.textContent).toBe(
      "審査：令和8年3月16日、令和8年3月17日、令和8年3月18日　12件・506問"
    );
    const dates = p.children[0];
    expect(dates.className).not.toContain("whitespace-nowrap");
    expect(
      [...dates.children].map((c) => [c.className, c.textContent])
    ).toEqual([
      ["whitespace-nowrap", "審査：令和8年3月16日、"],
      ["whitespace-nowrap", "令和8年3月17日、"],
      ["whitespace-nowrap", "令和8年3月18日"],
    ]);
    expect(p.children[1].className).toBe("whitespace-nowrap");
  });
});

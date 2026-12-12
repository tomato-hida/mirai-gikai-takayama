import { describe, expect, it } from "vitest";
import { siteConfig } from "@/config/site.config";
import { policyLinks } from "./footer.config";

describe("policyLinks", () => {
  it("「AI で読む方へ」の次に、設定のお問い合わせフォームへのリンクを新しいタブで出す", () => {
    const labels = policyLinks.map((link) => link.label);
    const index = labels.indexOf("誤りの報告・お問い合わせ");
    expect(index).toBe(labels.indexOf("AI で読む方へ") + 1);
    expect(policyLinks[index]).toEqual({
      label: "誤りの報告・お問い合わせ",
      href: siteConfig.operator.contactUrl,
      external: true,
    });
  });
});

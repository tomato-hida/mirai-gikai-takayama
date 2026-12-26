import { renderToStaticMarkup } from "react-dom/server";
import { describe, expect, it } from "vitest";
import { parseMarkdown } from "./index";

describe("parseMarkdown", () => {
  it("should not allow malicious iframe elements", async () => {
    const markdown = `<iframe src="https://malicious.com/evil" onload="alert('XSS')"></iframe>

https://www.youtube.com/watch?v=safe123`;

    const result = await parseMarkdown(markdown);
    const html = renderToStaticMarkup(result);

    // 悪意のあるiframeは削除され、YouTube埋め込みだけが残ることを確認
    expect(html).not.toContain("malicious.com");
    expect(html).not.toContain("onload");
    expect(html).toContain('src="https://www.youtube.com/embed/safe123"');
  });

  it("外部リンクは、字と住所を変えずに、新しいタブと外へ出る印を付ける", async () => {
    const html = renderToStaticMarkup(
      await parseMarkdown("- [a_b.pdf](https://example.com/a_b.pdf#page=3)")
    );
    expect(html).toMatch(
      /<a href="https:\/\/example\.com\/a_b\.pdf#page=3" target="_blank" rel="noopener noreferrer"[^>]*>a_b\.pdf<svg[^>]*aria-hidden="true"/
    );
    expect(html.match(/<svg/g)).toHaveLength(1);
  });

  it("サイトの中のリンクには印を付けない", async () => {
    const html = renderToStaticMarkup(
      await parseMarkdown("[よくあるご質問](/faq)")
    );
    expect(html).toContain('<a href="/faq">よくあるご質問</a>');
    expect(html).not.toContain("<svg");
  });
});

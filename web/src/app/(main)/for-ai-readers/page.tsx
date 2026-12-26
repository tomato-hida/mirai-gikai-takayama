import type { Metadata } from "next";
import { ExternalTextLink } from "@/components/external-text-link";
import {
  LegalPageLayout,
  LegalParagraph,
  LegalSectionTitle,
} from "@/components/layouts/legal-page-layout";
import { siteConfig } from "@/config/site.config";
import { loadAiReadersData } from "@/features/ai-readers/server/loaders/load-ai-readers-data";
import {
  AI_READERS_TITLE,
  buildAiReadersDocument,
  splitLineByUrl,
} from "@/features/ai-readers/shared/ai-readers-content";

export const dynamic = "force-dynamic";

export const metadata: Metadata = {
  title: `${AI_READERS_TITLE} | ${siteConfig.siteName}`,
  description: `${siteConfig.siteName}を AI で読むときの説明`,
};

/**
 * 高山市版: 「AI で読む方へ」。文言は ai-readers-content.ts にあり、/llms.txt と同じ中身を出す。
 * 「・」は箇条書きの部品を使わず、文字のまま出す。行の中の URL はリンクにする。
 * サイトの外の URL（高山市議会の公式サイト）だけ、外へ出る印を付ける。
 */
export default async function ForAiReadersPage() {
  const doc = buildAiReadersDocument(await loadAiReadersData());

  return (
    <LegalPageLayout title={doc.title} description={doc.intro}>
      {doc.sections.map((section) => (
        <section key={section.heading} className="space-y-3">
          <LegalSectionTitle>{section.heading}</LegalSectionTitle>
          <div className="space-y-1">
            {section.lines.map((line) => (
              <LegalParagraph key={line}>
                {splitLineByUrl(line).map((part, i) => {
                  if (!part.isUrl) {
                    return part.text;
                  }
                  if (part.text === siteConfig.councilBaseUrl) {
                    return (
                      <ExternalTextLink
                        // biome-ignore lint/suspicious/noArrayIndexKey: 行を分けた順は変わらない
                        key={i}
                        href={part.text}
                        className="break-words underline underline-offset-2"
                      >
                        {part.text}
                      </ExternalTextLink>
                    );
                  }
                  return (
                    <a
                      // biome-ignore lint/suspicious/noArrayIndexKey: 行を分けた順は変わらない
                      key={i}
                      href={part.text}
                      className="break-all underline underline-offset-2"
                    >
                      {part.text}
                    </a>
                  );
                })}
              </LegalParagraph>
            ))}
          </div>
        </section>
      ))}
    </LegalPageLayout>
  );
}

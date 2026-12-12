import type { Metadata } from "next";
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
} from "@/features/ai-readers/shared/ai-readers-content";

export const dynamic = "force-dynamic";

export const metadata: Metadata = {
  title: `${AI_READERS_TITLE} | ${siteConfig.siteName}`,
  description: `${siteConfig.siteName}を AI で読むときの説明`,
};

/**
 * 高山市版: 「AI で読む方へ」。文言は ai-readers-content.ts にあり、/llms.txt と同じ中身を出す。
 * 「・」は箇条書きの部品を使わず、文字のまま出す。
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
              <LegalParagraph key={line}>{line}</LegalParagraph>
            ))}
          </div>
        </section>
      ))}
    </LegalPageLayout>
  );
}

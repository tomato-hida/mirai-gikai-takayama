import type { Metadata } from "next";
import {
  LegalPageLayout,
  LegalParagraph,
  LegalSectionTitle,
} from "@/components/layouts/legal-page-layout";
import { Container } from "@/components/layouts/container";
import { siteConfig } from "@/config/site.config";

export const metadata: Metadata = {
  title: `利用規約 | ${siteConfig.siteName}`,
  description: `${siteConfig.siteName}の利用規約`,
};

/**
 * 高山市版の利用規約（2026-12-04 に全文を差し替え）。
 * 文言はチャットの側で用意したもの。第7条の裁判所は operator.jurisdiction から出す。
 */
export default function TermsPage() {
  return (
    <LegalPageLayout
      title="利用規約"
      description={`${siteConfig.siteName}をご利用いただくにあたっての基本的なルールを定めています。`}
      className="pt-24 md:pt-12"
    >
      <Container className="space-y-10">
        <LegalParagraph className="text-right">
          最終更新日：2026年12月4日
        </LegalParagraph>

        <section className="space-y-4">
          <LegalSectionTitle>第1条（このサイトについて）</LegalSectionTitle>
          <LegalParagraph>
            このサイトは、高山市議会が公表している資料をもとに、個人がまとめたものです。高山市・高山市議会の公式サービスではありません。政党チームみらいが運営しているものでもありません。
          </LegalParagraph>
        </section>

        <section className="space-y-4">
          <LegalSectionTitle>第2条（情報の正確さ）</LegalSectionTitle>
          <LegalParagraph>
            議案の説明と答弁の要約は、運営者が資料から作ったものです。正確になるよう確かめていますが、誤りが無いことは保証しません。正確な内容は、各ページの出典にある市の資料で確かめてください。
          </LegalParagraph>
        </section>

        <section className="space-y-4">
          <LegalSectionTitle>第3条（してはいけないこと）</LegalSectionTitle>
          <LegalParagraph>
            サーバーに過剰な負荷をかけること、サイトの内容を書き換えて誤解を招く形で広めること、運営者や市・市議会になりすますことは、しないでください。
          </LegalParagraph>
        </section>

        <section className="space-y-4">
          <LegalSectionTitle>第4条（引用と転載）</LegalSectionTitle>
          <LegalParagraph>
            サイトの内容を引用するときは、出典としてこのサイトの名前を示してください。議案や答弁の中身を伝えるときは、市の資料もあわせて示してください。プログラムは
            AGPL-3.0 で公開しています。
          </LegalParagraph>
        </section>

        <section className="space-y-4">
          <LegalSectionTitle>第5条（変更と停止）</LegalSectionTitle>
          <LegalParagraph>
            運営者は、予告なくサイトの内容を変えたり、公開をやめたりすることがあります。それによって生じた損害について、責任を負いません。
          </LegalParagraph>
        </section>

        <section className="space-y-4">
          <LegalSectionTitle>第6条（規約の変更）</LegalSectionTitle>
          <LegalParagraph>
            この規約は、必要に応じて変えることがあります。変えたあとにサイトを使った場合、変えた規約に同意したものとします。
          </LegalParagraph>
        </section>

        <section className="space-y-4">
          <LegalSectionTitle>第7条（準拠法・管轄）</LegalSectionTitle>
          <LegalParagraph>
            この規約は日本法に従います。このサイトに関する争いは、
            {siteConfig.operator.jurisdiction}
            を第一審の専属的合意管轄裁判所とします。
          </LegalParagraph>
        </section>
      </Container>
    </LegalPageLayout>
  );
}

import type { Metadata } from "next";
import { Container } from "@/components/layouts/container";
import {
  LegalPageLayout,
  LegalParagraph,
  LegalSectionTitle,
} from "@/components/layouts/legal-page-layout";
import { siteConfig } from "@/config/site.config";

export const metadata: Metadata = {
  title: `プライバシーポリシー | ${siteConfig.siteName}`,
  description: `${siteConfig.siteName}のプライバシーポリシー`,
};

/**
 * 高山市版のプライバシーポリシー（2026-12-04 に全文を差し替え）。
 * 文言はチャットの側で用意したもの。変えるときは、サイトの作り（Cookie・外部の読み込み・
 * サーバーの記録）と食い違わないことを確かめること。
 * 箇条書きは部品を使わず「・」を文字のまま出す。
 */
export default function PrivacyPage() {
  return (
    <LegalPageLayout
      className="bg-transparent pt-24 md:pt-12"
      title="プライバシーポリシー"
      description={`${siteConfig.siteName}における個人情報の取り扱いについてご説明します。`}
    >
      <Container className="space-y-8">
        <p className="text-sm text-mirai-text-muted">
          最終更新日：2026年12月4日
        </p>

        <section className="space-y-4">
          <LegalSectionTitle>1. 集めている情報</LegalSectionTitle>
          <LegalParagraph>
            このサイトは、利用者の氏名、メールアドレスなどの個人情報を集めていません。会員登録やログインの機能はありません。
          </LegalParagraph>
        </section>

        <section className="space-y-4">
          <LegalSectionTitle>2. Cookie とブラウザへの保存</LegalSectionTitle>
          <LegalParagraph>
            アクセス解析（Google
            アナリティクスなど）は使っていません。利用者を見分けたり追跡したりするための
            Cookie は使っていません。
          </LegalParagraph>
          <LegalParagraph>
            次の2つだけを、お使いのブラウザに保存します。どちらも、利用者を見分ける情報を含みません。
            <br />
            ・説明の詳しさ（やさしい版／くわしい版）の選択
            <br />
            ・説明を切り替えたときの画面の位置（切り替えの直後だけ）
          </LegalParagraph>
        </section>

        <section className="space-y-4">
          <LegalSectionTitle>3. サーバーの記録</LegalSectionTitle>
          <LegalParagraph>
            サイトを置いているサーバーには、アクセスの記録（日時、IP
            アドレス、開いたページなど）が自動で残ります。検索した言葉はページの住所（URL）に入るので、この記録に含まれます。この記録は、障害や不正なアクセスへの対応にだけ使います。運営者が検索の言葉を別に集めることはありません。
          </LegalParagraph>
        </section>

        <section className="space-y-4">
          <LegalSectionTitle>4. 外部のサービス</LegalSectionTitle>
          <LegalParagraph>
            ページを開いただけで、外部のサービスへ情報が送られることはありません。共有ボタン（X、Facebook、LINE、Threads）は、押したときにだけ各サービスのページを開きます。
          </LegalParagraph>
        </section>

        <section className="space-y-4">
          <LegalSectionTitle>5. 問い合わせフォーム</LegalSectionTitle>
          <LegalParagraph>
            問い合わせと誤りの報告には、Google
            フォームを使っています。書かれた内容は Google
            のサービスに保存され、運営者が読みます。返事が要る場合を除き、氏名や連絡先は書かないでください。書かれた内容は、サイトの誤りを直すことと、問い合わせへの対応にだけ使います。
          </LegalParagraph>
        </section>

        <section className="space-y-4">
          <LegalSectionTitle>6. 載せている個人の名前</LegalSectionTitle>
          <LegalParagraph>
            このサイトには、高山市議会が公表している資料（通告書、会議録、ぎかいだより）にある議員の氏名を載せています。答弁した職員の氏名、請願者や陳情者の氏名は載せていません。
          </LegalParagraph>
        </section>

        <section className="space-y-4">
          <LegalSectionTitle>7. 変更</LegalSectionTitle>
          <LegalParagraph>
            この文書は、必要に応じて変えることがあります。変えたときは、このページに載せます。
          </LegalParagraph>
        </section>

        <section className="space-y-4">
          <LegalSectionTitle>8. 問い合わせ先</LegalSectionTitle>
          <LegalParagraph>運営者：{siteConfig.operator.name}</LegalParagraph>
          <LegalParagraph>
            <a
              href={siteConfig.operator.contactUrl}
              target="_blank"
              rel="noreferrer"
              className="underline underline-offset-2"
            >
              お問い合わせフォーム
            </a>
          </LegalParagraph>
        </section>
      </Container>
    </LegalPageLayout>
  );
}

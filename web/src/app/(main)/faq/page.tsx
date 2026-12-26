import type { Metadata } from "next";
import Link from "next/link";
import { ExternalTextLink } from "@/components/external-text-link";
import { Container } from "@/components/layouts/container";
import { routes } from "@/lib/routes";
import {
  LegalPageLayout,
  LegalParagraph,
  LegalSectionTitle,
} from "@/components/layouts/legal-page-layout";
import { siteConfig } from "@/config/site.config";

export const metadata: Metadata = {
  title: `よくあるご質問 | ${siteConfig.siteName}`,
  description: `${siteConfig.siteName}に関するよくあるご質問`,
};

type FaqItem = {
  question: string;
  answer: React.ReactNode;
};

const faqs: FaqItem[] = [
  {
    question: `${siteConfig.siteName}とは何ですか？`,
    answer:
      "高山市議会の公表資料をもとに、議案と一般質問を読みやすい形に置き直した、個人のまとめです。議案には「やさしい版」と「くわしい版」の説明があり、一部の議案には委員会の審査（論点と、質疑の要約）があります。一般質問には通告された項目と答弁の要約があります。",
  },
  {
    question: "高山市や高山市議会の公式サービスですか？",
    answer: (
      <>
        {
          "いいえ。高山市や高山市議会の公式サービスではありません。個人が、市議会の公表資料をもとに作っています。高山市議会の公式サイトは、このサイトとは別にあります："
        }
        <ExternalTextLink
          href={siteConfig.councilBaseUrl}
          className="whitespace-nowrap underline underline-offset-2"
        >
          高山市議会の公式サイト
        </ExternalTextLink>
      </>
    ),
  },
  {
    question: "チームみらいの公式サービスですか？",
    answer:
      "いいえ。チームみらいが開発・公開した「みらい議会」をもとに、個人が作って運営しているものです。チームみらいが運営しているものではありません。",
  },
  {
    question: "情報はどこから取っていますか？",
    answer:
      "議案は市が公表した提出議案の資料と上程議案一覧、一般質問は議会が公表した通告、答弁と審議の経過は高山市議会の会議録、委員会の審査は委員会記録をもとにしています。もとの資料は、各ページの「出典」から開けます。会議録から入れた内容は、文の中に【会議録 第○号から】と書いてあります。委員会記録は、「委員会の審査」の欄の終わりに、委員会の名前と日付を書いてあります。",
  },
  {
    question: "内容は正確ですか？",
    answer:
      "資料の読み取りと説明の作成に AI を使っています。「くわしい版」と、答弁や質疑の要約の数字と固有名詞は、もとの資料の文字のままにし、機械で照らし合わせています。ただし、人が原本と一つずつ照らしたものではありません。このサイトと市の資料が食い違うときは、市の資料が正しいものとして扱ってください。",
  },
  {
    question: "「やさしい版」と「くわしい版」はどう違いますか？",
    answer:
      "「やさしい版」は、内容を言い換えた短い説明です。「くわしい版」は、金額や条文、審議の経過を、もとの資料の言葉で書いたものです。ページの「説明をもっと詳しく」で切り替えられます。",
  },
  {
    question: "答弁はどのように載せていますか？",
    answer:
      "会議録をもとに、答弁した人が述べたことだけを要約しています。答弁した人は役職だけを書き、氏名は入れていません。一般質問の項目は、通告の文言のままです。委員会の審査では、委員の問いも要約しています。論点は、委員長の言葉のままです。正確な発言は、高山市議会の会議録で確かめてください。",
  },
  {
    question: "載っていないものはありますか？",
    answer:
      "答弁した職員の氏名、請願者の名前、人事案件の個人名は入れていません。議案書、会議録、委員会記録に書かれていない理由や経過は、このサイトにもありません。",
  },
  {
    question: "AI に読ませて使えますか？",
    answer: (
      <>
        {
          "使えます。ご自身のパソコンやスマホに入っている AI にこのサイトを見せて、知りたいことをそのまま聞いてみてください。AI が読み違えないための説明を「"
        }
        <Link
          href={routes.forAiReaders()}
          className="underline underline-offset-2"
        >
          AI で読む方へ
        </Link>
        {"」にまとめてあります。"}
      </>
    ),
  },
  {
    question: "不具合や意見はどこに連絡すればいいですか？",
    answer: (
      <>
        {"「"}
        <a
          href={siteConfig.operator.contactUrl}
          target="_blank"
          rel="noreferrer"
          className="underline underline-offset-2"
        >
          お問い合わせフォーム
        </a>
        {
          "」からお願いします。誤りの報告も同じフォームで受け付けています。なお、高山市・高山市議会や、チームみらいの窓口への連絡はご遠慮ください。"
        }
      </>
    ),
  },
];

export default function FaqPage() {
  return (
    <LegalPageLayout
      title="よくあるご質問"
      description={`${siteConfig.siteName}に関するよくあるご質問をまとめています。`}
      className="pt-24 md:pt-12"
    >
      <Container className="space-y-10">
        {faqs.map((faq) => (
          <section key={faq.question} className="space-y-3">
            <LegalSectionTitle>{faq.question}</LegalSectionTitle>
            <LegalParagraph>{faq.answer}</LegalParagraph>
          </section>
        ))}
      </Container>
    </LegalPageLayout>
  );
}

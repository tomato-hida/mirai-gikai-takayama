import type { Route } from "next";
import Link from "next/link";
import { Container } from "@/components/layouts/container";
import { siteConfig } from "@/config/site.config";
import { env } from "@/lib/env";
import { routes } from "@/lib/routes";
import { AI_PASTE_HEADING, buildAiPasteText } from "./ai-paste-text";
import { CopyTextButton } from "./copy-text-button";

/**
 * 高山市版: ホームの一番上。画像は置かず、キャッチコピーとサイトの使い方を文字で出す。
 * 「・」は箇条書きの部品を使わず、文字のまま出す。
 */
export function Hero() {
  const aiPasteText = buildAiPasteText(siteConfig.siteName, env.webUrl);
  return (
    // モバイルではヘッダー（fixed top-4 h-16）の下から始める。md: 以上は MainLayout の上余白がある
    <Container className="pt-24 pb-2 md:pt-6">
      {/* 3行の切れ目は <br /> で固定。1行に入らない幅では、その行の中で折れる */}
      {/* 高山市版: スマホの幅（md 未満）だけ、5行の切れ目にする。md 以上は前の3行のまま */}
      {/* 後ろに青海波（globals.css の bg-seigaiha）。地の色はこの場所の背景（main の bg-mirai-surface）と同じ。
          横は -mx-3 と px-3 で打ち消し、文字の横の位置は変えない */}
      <p className="bg-seigaiha [--seigaiha-ground:var(--color-mirai-surface)] [--wave:#dfe4ea] -mx-3 rounded-lg px-3 py-3 font-bold text-xl md:text-2xl leading-relaxed">
        {/* 1行目は md 以上では前と同じ1つの文のまま出す（文を分けると字の位置がわずかにずれるため） */}
        <span className="hidden md:inline">
          {`${siteConfig.councilName}で、何が出されて、何が質されて`}
        </span>
        <span className="md:hidden">
          {`${siteConfig.councilName}で、`}
          <br />
          {"何が出されて、何が質されて"}
        </span>
        <br />
        {"どう答えて、どう決まったか。"}
        <br />
        {"記録を、AI と一緒に"}
        <br className="md:hidden" />
        {"読める形に並べました。"}
      </p>
      {siteConfig.features.showTeamMiraiSection && (
        <p className="mt-2 font-lexend text-xs">powered by Team Mirai & AI</p>
      )}

      <div className="py-4 space-y-3 text-sm leading-relaxed">
        {/* 高山市版: 載せている範囲の2行。2行の切れ目は <br /> で固定。「会期の一覧」の4文字だけをリンクにする */}
        {/* features.preOpenNotice が true のときは、プレオープン中のお知らせ（前の文）を出す。
            lg:-mr-2：lg 以上（左右の余白 32px）で、前の文の1行目（約643px）が本文の幅（636px）で折れないよう、右の余白に8pxはみ出してよいことにする */}
        {siteConfig.features.preOpenNotice ? (
          <p data-testid="pre-open-notice" className="lg:-mr-2">
            {
              "プレオープン中です。いまの議員の任期（令和5年5月〜）の分を、新しい会期から順に載せています。"
            }
            <br />
            {"いま入っている会期は「"}
            <Link
              href={routes.sessions() as Route}
              className="underline underline-offset-2 hover:text-primary-accent"
            >
              会期の一覧
            </Link>
            {"」で見られます。"}
          </p>
        ) : (
          <p data-testid="coverage-notice">
            {"いまの議員の任期（令和5年5月〜）の分を載せています。"}
            <br />
            {"入っている会期は「"}
            <Link
              href={routes.sessions() as Route}
              className="underline underline-offset-2 hover:text-primary-accent"
            >
              会期の一覧
            </Link>
            {"」で見られます。"}
          </p>
        )}
        <h2 className="font-bold">このサイトの使い方</h2>
        <div className="space-y-1">
          <p>
            {
              "・上の「一般質問」「議案」「委員会」「議員」を押すと、それぞれの一覧に移ります。"
            }
          </p>
          <p>{"・会期ごとの議案は、その下に並んでいる会期名から選べます。"}</p>
          <p>{"・言葉で探すときは、右上の虫めがねを押してください。"}</p>
        </div>

        <h2 className="font-bold">おすすめの読み方</h2>
        <p>
          {
            "ご自身のパソコンやスマホに入っている AI にこのサイトを見せてください。そのあと、AIに"
          }
          <br />
          {
            "「この議案は自分の暮らしに関係ある？」「子育てについて、議会で何が話された？」"
          }
          <br />
          {"「議会は、市が出した議案をどこまで質している？」など"}
          <br />
          {"知りたいことをそのまま聞いてみてください。"}
          <br />
          {"AI に読ませるときの注意は「"}
          <Link
            href={routes.forAiReaders() as Route}
            className="underline underline-offset-2 hover:text-primary-accent"
          >
            AI で読む方へ
          </Link>
          {"」にまとめてあります。"}
        </p>

        {/* 高山市版: AI に貼る文。文はサーバーの HTML に最初から入れ、手で選んで写せるようにする */}
        <div className="pt-1">
          <h3 className="font-bold">{AI_PASTE_HEADING}</h3>
          {/* md 未満は左右の余白を少し詰める（375px で2行目が2文字だけ折れていた） */}
          <div className="mt-1 rounded-lg border border-mirai-border bg-white px-3 py-2 max-md:px-2.5">
            <p className="whitespace-pre-line [overflow-wrap:anywhere]">
              {aiPasteText}
            </p>
          </div>
          <CopyTextButton text={aiPasteText} />
        </div>
      </div>
    </Container>
  );
}

import Image from "next/image";
import { siteConfig } from "@/config/site.config";
import { LinkButton } from "./link-button";

export function About() {
  return (
    <div className="py-10">
      <div className="flex flex-col gap-4">
        {/* ヘッダー */}
        <div className="flex flex-col gap-4">
          <h2>
            <Image
              src="/icons/about-typography.svg"
              alt="About"
              width={143}
              height={36}
              priority
            />
          </h2>
          <p className="text-sm font-bold text-primary-accent">
            {siteConfig.siteName}とは
          </p>
        </div>

        {/* コンテンツ */}
        <div className="flex flex-col gap-6">
          <div className="flex flex-col gap-3">
            <h3 className="text-2xl font-bold leading-[43.2px]">
              議会の記録を
              <br />
              AI と一緒に読める形に
            </h3>
            {/* 高山市版: siteDescription からの組み立てをやめ、高山版の文にした（2026-12-04） */}
            <p className="text-[15px] leading-[28px] text-black">
              {
                "みらい議会＠高山市は、高山市議会で、何が出されて、何が質されて、どう答えて、どう決まったかを、記録から並べたサイトです。高山市議会が公表している資料をもとに、個人が作っています。"
              }
            </p>
          </div>

          {/* もっと詳しく知るボタン */}
          {siteConfig.externalLinks.aboutNote && (
            <LinkButton
              href={siteConfig.externalLinks.aboutNote}
              icon={{
                src: "/icons/note-icon.png",
                alt: "note",
                width: 25,
                height: 25,
              }}
            >
              {siteConfig.siteName}とは
            </LinkButton>
          )}

          {/* 非公式運営時: 帰属・免責表記 */}
          {!siteConfig.features.showTeamMiraiSection && (
            <div className="flex flex-col gap-4 pt-2 border-t border-gray-200">
              <div className="flex flex-col gap-2 text-[13px] leading-relaxed text-[#404040]">
                <p>
                  このサイトは「チームみらい」開発の「みらい議会」をベースに作成しています。
                </p>

                <div className="flex flex-col gap-4">
                  {/* 高山市版: md 未満では、余白と字を少し小さくし、それでも入らない幅では折り返す（375px で 19px はみ出していた） */}
                  <LinkButton
                    href="https://gikai.team-mir.ai/"
                    className="max-md:max-w-full max-md:whitespace-normal max-md:px-4"
                    textClassName="max-md:text-[13px]"
                    icon={{
                      src: "/icons/interview-icon-3.svg",
                      alt: "",
                      width: 18,
                      height: 17,
                    }}
                  >
                    本家「みらい議会」（国会版）を見に行く
                  </LinkButton>
                </div>
              </div>

              <div className="flex flex-col gap-1 text-[13px] leading-relaxed text-[#404040]">
                <p>
                  これは政党チームみらいが運営しているものではありません。
                  {siteConfig.additionalDisclaimers.map((text) => (
                    <span key={text}>
                      <br />
                      {text}
                    </span>
                  ))}
                </p>
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}

import { ExternalLink } from "lucide-react";
import type { YosanNaviLink } from "../../../shared/utils/yosan-navi-links";

interface YosanNaviSectionProps {
  links: YosanNaviLink[];
}

/**
 * 高山市版: 当初予算の議案の詳細ページから、予算ナビ＠高山市へのリンクの欄。
 * やさしい版・くわしい版で同じものを出す。リンクが無い議案では何も出さない。
 * どの議案に付けるかは shared/utils/yosan-navi-links.ts の表で決める。
 */
export function YosanNaviSection({ links }: YosanNaviSectionProps) {
  if (links.length === 0) {
    return null;
  }
  return (
    <section className="my-8" aria-labelledby="yosan-navi-heading">
      <h2 id="yosan-navi-heading" className="text-[22px] font-bold mb-4">
        この予算の中身を見る
      </h2>
      <div className="bg-white rounded-lg border p-5 pc:p-6">
        <div className="flex flex-col items-start gap-2">
          {links.map((link) => (
            <a
              key={link.href}
              href={link.href}
              target="_blank"
              rel="noopener noreferrer"
              className="inline-flex items-center gap-1.5 text-sm font-medium text-primary-accent hover:underline"
            >
              {link.label}
              <ExternalLink className="w-4 h-4 shrink-0" />
            </a>
          ))}
        </div>
        <p className="mt-3 text-xs leading-relaxed text-mirai-text-secondary">
          予算ナビ＠高山市は、このサイトと同じ運営者が、市の予算書や事業シートをもとに作ったサイトです。
        </p>
      </div>
    </section>
  );
}

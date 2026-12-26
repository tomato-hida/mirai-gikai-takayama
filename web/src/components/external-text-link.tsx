import { ExternalLink } from "lucide-react";
import type { ReactNode } from "react";
import { cn } from "@/lib/utils";

interface ExternalTextLinkProps {
  href: string;
  className?: string;
  children: ReactNode;
}

/**
 * 高山市版: 文の中に置く、サイトの外へのリンク。字の終わりに外へ出る印を付ける。
 * 印だけが次の行に落ちないよう、リンクを1つの箱（inline-block）にして右の余白で場所を取り、
 * 印は流れの外に置く。印の高さは行の高さに合わせ、字と縦の中心をそろえる。
 */
export function ExternalTextLink({
  href,
  className,
  children,
}: ExternalTextLinkProps) {
  return (
    <a
      href={href}
      target="_blank"
      rel="noopener noreferrer"
      className={cn("inline-block pr-5 align-top", className)}
    >
      {children}
      <ExternalLink className="absolute ml-1 inline h-[1lh] w-4" />
    </a>
  );
}

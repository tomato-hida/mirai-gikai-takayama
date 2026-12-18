import { MessageCircle, User, Users } from "lucide-react";
import type { ReactNode } from "react";

/**
 * 高山市版: 問いと答弁の吹き出し。一般質問の詳細ページ（question-chat-view.tsx）と、
 * 議案の詳細ページの「委員会の審査」の両方から使う。
 * label を渡さないときは、一般質問のページのもとの形と同じ HTML になる。
 */
export function ChatBubbleQuestion({
  text,
  label,
}: {
  text: string;
  /** 吹き出しの上に出す札（委員会の審査：番号・委員・論点の札） */
  label?: ReactNode;
}) {
  const icon = (
    <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-primary text-primary-foreground">
      <User className="h-4 w-4" />
    </div>
  );
  if (label == null) {
    return (
      <div className="flex items-end justify-end gap-2">
        <div className="max-w-[75%] bg-primary text-primary-foreground rounded-2xl rounded-br-sm px-4 py-3">
          <p className="text-sm leading-relaxed">{text}</p>
        </div>
        {icon}
      </div>
    );
  }
  return (
    <div className="flex items-end justify-end gap-2">
      <div className="max-w-[75%]">
        <div className="mb-1 flex flex-wrap items-center justify-end gap-x-2 gap-y-1 text-xs text-mirai-text-secondary">
          {label}
        </div>
        <div className="bg-primary text-primary-foreground rounded-2xl rounded-br-sm px-4 py-3">
          <p className="text-sm leading-relaxed">{text}</p>
        </div>
      </div>
      {icon}
    </div>
  );
}

export function ChatBubbleAnswer({
  text,
  role,
  name,
  tone,
}: {
  text: string;
  role: string;
  name: string;
  /**
   * 高山市版: 請願の審査の答え（請願者・紹介議員。2026-12-18）だけ "petition"。理事者の答弁と見分けるため、
   * 札を枠で囲み、吹き出しを点線の枠にして、絵を変える。渡さないときは、もとの形と同じ HTML
   */
  tone?: "petition";
}) {
  if (tone === "petition") {
    return (
      <div className="flex items-end gap-2" data-answer-tone="petition">
        <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-full border border-dashed border-mirai-text-secondary bg-white">
          <Users className="h-4 w-4 text-mirai-text-secondary" />
        </div>
        <div className="max-w-[75%]">
          <p className="mb-1 text-xs text-mirai-text">
            <span className="inline-block rounded-full border border-mirai-text-secondary px-2 py-0.5 font-semibold">
              {role}
              {name ? `　${name}` : ""}
            </span>
          </p>
          <div className="rounded-2xl rounded-bl-sm border border-dashed border-mirai-text-secondary bg-white px-4 py-3">
            <p className="text-sm leading-relaxed text-mirai-text">{text}</p>
          </div>
        </div>
      </div>
    );
  }
  return (
    <div className="flex items-end gap-2">
      <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-mirai-surface-muted border border-border">
        <MessageCircle className="h-4 w-4 text-mirai-text-secondary" />
      </div>
      <div className="max-w-[75%]">
        <p className="mb-1 text-xs text-mirai-text-secondary">
          {role}
          {name ? `　${name}` : ""}
        </p>
        <div className="rounded-2xl rounded-bl-sm bg-card border border-border px-4 py-3">
          <p className="text-sm leading-relaxed text-mirai-text">{text}</p>
        </div>
      </div>
    </div>
  );
}

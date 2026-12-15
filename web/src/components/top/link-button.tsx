import Image from "next/image";
import type { ReactNode } from "react";
import { Button } from "@/components/ui/button";
import { cn } from "@/lib/utils";

interface LinkButtonProps {
  href: string;
  icon: {
    src: string;
    alt: string;
    width: number;
    height: number;
  };
  children: ReactNode;
  target?: string;
  rel?: string;
  /** ボタン（a）に足す class（高山市版: スマホの幅で横にはみ出さないように） */
  className?: string;
  /** 文字（span）に足す class */
  textClassName?: string;
}

export function LinkButton({
  href,
  icon,
  children,
  target = "_blank",
  rel = "noopener noreferrer",
  className,
  textClassName,
}: LinkButtonProps) {
  return (
    <Button
      asChild
      variant="outline"
      className={cn("w-fit rounded-full px-6 py-3 h-auto", className)}
    >
      <a href={href} target={target} rel={rel}>
        <Image
          src={icon.src}
          alt={icon.alt}
          width={icon.width}
          height={icon.height}
          className="flex-shrink-0"
        />
        <span className={cn("text-[15px] font-bold", textClassName)}>
          {children}
        </span>
        <Image
          src="/icons/arrow-right.svg"
          alt=""
          width={16}
          height={15}
          className="flex-shrink-0"
        />
      </a>
    </Button>
  );
}

"use client";

import { useEffect, useRef, useState } from "react";
import {
  AI_PASTE_BUTTON_LABEL,
  AI_PASTE_COPIED_LABEL,
  AI_PASTE_FAILED_LABEL,
} from "./ai-paste-text";

type CopyState = "idle" | "copied" | "failed";

/**
 * 高山市版: 文をコピーするボタン。押したあと2秒ほど「コピーしました」。
 * ブラウザが断ったときは、ボタンの文字で知らせる（確認の窓は出さない）。外へ通信しない・何も保存しない。
 */
export function CopyTextButton({ text }: { text: string }) {
  const [state, setState] = useState<CopyState>("idle");
  const timer = useRef<ReturnType<typeof setTimeout> | null>(null);

  useEffect(
    () => () => {
      if (timer.current) clearTimeout(timer.current);
    },
    []
  );

  const handleClick = async () => {
    if (timer.current) clearTimeout(timer.current);
    try {
      if (!navigator.clipboard?.writeText) throw new Error("no clipboard");
      await navigator.clipboard.writeText(text);
      setState("copied");
      timer.current = setTimeout(() => setState("idle"), 2000);
    } catch {
      setState("failed");
    }
  };

  const label =
    state === "copied"
      ? AI_PASTE_COPIED_LABEL
      : state === "failed"
        ? AI_PASTE_FAILED_LABEL
        : AI_PASTE_BUTTON_LABEL;

  return (
    <button
      type="button"
      onClick={handleClick}
      aria-live="polite"
      className="mt-2 max-w-full rounded-full border border-mirai-text bg-white px-4 py-1.5 text-left text-sm font-bold hover:bg-gray-50 cursor-pointer"
    >
      {label}
    </button>
  );
}

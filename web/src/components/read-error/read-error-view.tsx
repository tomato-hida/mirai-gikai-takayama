"use client";

import { useEffect } from "react";

/**
 * 高山市版: DB を読めなかったときの画面（2026-12-19。運用 第2段階）。
 * 議案などのページで読み取りが投げた誤りは、error.tsx がこれを出す（番号は 500。404 にはしない）。
 */
export function ReadErrorView({
  error,
}: {
  error: Error & { digest?: string };
}) {
  useEffect(() => {
    console.error("ページを読み込めませんでした:", error);
  }, [error]);

  return (
    <div className="container mx-auto px-4 pt-28 pb-16 md:py-16">
      <div className="mx-auto max-w-xl text-center">
        <p className="text-lg font-bold">いま読み込めません。</p>
        <p className="mt-2">少し時間をおいて、もう一度開いてください。</p>
      </div>
    </div>
  );
}

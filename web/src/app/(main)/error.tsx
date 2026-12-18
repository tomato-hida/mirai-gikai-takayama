"use client";

import { ReadErrorView } from "@/components/read-error/read-error-view";

// 高山市版: ページの読み取りが投げたとき（DB を読めなかったときなど）の画面。ヘッダーとフッターは layout が出す
export default function MainError({
  error,
}: {
  error: Error & { digest?: string };
}) {
  return <ReadErrorView error={error} />;
}

"use client";

import { ReadErrorView } from "@/components/read-error/read-error-view";

// 高山市版: 議案のページを読めなかったときは、「いま読み込めません」（2026-12-19。もとは再読み込みのボタンだけ）
export default function BillDetailError({
  error,
}: {
  error: Error & { digest?: string };
}) {
  return <ReadErrorView error={error} />;
}

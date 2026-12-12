import { cn } from "@/lib/utils";

interface BillNumberProps {
  billNumber: string | null | undefined;
  className?: string;
}

/**
 * 議案番号（例: 「議第81号」「請願第1号」）
 *
 * 高山市版で追加。件名が同じ議案（人事案件など）を区別するため、
 * 一覧のカードと議案詳細の見出しに表示する。空文字（未設定）のときは何も表示しない。
 */
export function BillNumber({ billNumber, className }: BillNumberProps) {
  const value = billNumber?.trim();
  if (!value) {
    return null;
  }

  return (
    <span
      className={cn(
        "text-xs font-medium text-muted-foreground whitespace-nowrap",
        className
      )}
    >
      {value}
    </span>
  );
}

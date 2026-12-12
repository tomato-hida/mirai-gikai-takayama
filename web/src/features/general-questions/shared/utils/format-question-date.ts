/**
 * 高山市版: 質問した日（"2026-09-15"）を「2026年9月15日」にする。
 * 形が違う・空のときは null（日付を出さない）。
 */
export function formatQuestionDate(
  date: string | null | undefined
): string | null {
  if (!date) return null;
  const m = /^(\d{4})-(\d{2})-(\d{2})$/.exec(date);
  if (!m) return null;
  const [, y, mo, d] = m;
  return `${Number(y)}年${Number(mo)}月${Number(d)}日`;
}

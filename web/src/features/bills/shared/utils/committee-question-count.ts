/**
 * 高山市版: 議案のカードの札「委員会の質疑 ○問」に使う数を、議案に付ける形にする。
 * 委員会の審査が無い議案には項目そのものを付けない（カードも、画面に渡すデータも前と同じにするため）。
 */
export function committeeQuestionCountField(
  billId: string,
  counts: ReadonlyMap<string, number>
): { committeeQuestionCount?: number } {
  const n = counts.get(billId);
  return n === undefined ? {} : { committeeQuestionCount: n };
}

/** 札の言葉（0問でも、審査が入っていれば出す） */
export function committeeQuestionBadgeLabel(count: number): string {
  return `委員会の質疑 ${count}問`;
}

import { committeeQuestionBadgeLabel } from "../../../shared/utils/committee-question-count";

/**
 * 高山市版: 委員会の審査がある議案のカードの札「委員会の質疑 ○問」。
 * 状態の札・議案番号・日付の行の下に、1行で置く（会期の議案一覧・ホーム・検索結果で同じ置き方）。
 */
export function CommitteeQuestionBadge({ count }: { count: number }) {
  return (
    <div>
      <span className="inline-flex items-center rounded-full border border-mirai-border px-2 py-0.5 text-xs text-mirai-text-secondary whitespace-nowrap">
        {committeeQuestionBadgeLabel(count)}
      </span>
    </div>
  );
}

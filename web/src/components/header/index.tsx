import { getSessionIdsWithCommitteeReviews } from "@/features/bill-committee-review/server/loaders/get-session-ids-with-committee-reviews";
import { getDifficultyLevel } from "@/features/bill-difficulty/server/loaders/get-difficulty-level";
import { getAllCouncilSessions } from "@/features/council-sessions/server/loaders/get-all-council-sessions";
import { getSessionIdsWithQuestions } from "@/features/general-questions/server/loaders/get-session-ids-with-questions";
import { readOrFallback } from "@/lib/read-or-fallback";
import { HeaderClient } from "./header-client";

export async function Header() {
  const [difficultyLevel, sessions, questionSessionIds, committeeSessionIds] =
    await Promise.all([
      getDifficultyLevel(),
      // 高山市版: DB を読めなかったら、並びを出さずにページは出す（覚えるのは unstable_cache の中の、読めたときだけ）
      readOrFallback(getAllCouncilSessions(), [], "ヘッダーの会期"),
      readOrFallback(
        getSessionIdsWithQuestions(),
        [],
        "ヘッダーの一般質問の会期"
      ),
      readOrFallback(
        getSessionIdsWithCommitteeReviews(),
        [],
        "ヘッダーの委員会の会期"
      ),
    ]);
  return (
    <HeaderClient
      difficultyLevel={difficultyLevel}
      sessions={sessions}
      questionSessionIds={questionSessionIds}
      committeeSessionIds={committeeSessionIds}
    />
  );
}

import { getDifficultyLevel } from "@/features/bill-difficulty/server/loaders/get-difficulty-level";
import { getAllCouncilSessions } from "@/features/council-sessions/server/loaders/get-all-council-sessions";
import { getSessionIdsWithCommitteeReviews } from "@/features/bill-committee-review/server/loaders/get-session-ids-with-committee-reviews";
import { getSessionIdsWithQuestions } from "@/features/general-questions/server/loaders/get-session-ids-with-questions";
import { HeaderClient } from "./header-client";

export async function Header() {
  const [difficultyLevel, sessions, questionSessionIds, committeeSessionIds] =
    await Promise.all([
      getDifficultyLevel(),
      getAllCouncilSessions(),
      getSessionIdsWithQuestions(),
      getSessionIdsWithCommitteeReviews(),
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

import "server-only";
import { getAllCouncilSessions } from "@/features/council-sessions/server/loaders/get-all-council-sessions";
import { getSessionIdsWithCommitteeReviews } from "./get-session-ids-with-committee-reviews";

/** 高山市版: 委員会の審査が入っている会期のうち、いちばん新しい会期の slug（無ければ null） */
export async function getLatestSessionWithCommitteeReviews(): Promise<
  string | null
> {
  const [sessions, ids] = await Promise.all([
    getAllCouncilSessions(),
    getSessionIdsWithCommitteeReviews(),
  ]);
  const set = new Set(ids);
  // getAllCouncilSessions は開始日の新しい順
  const latest = sessions.find((s) => set.has(s.id) && s.slug);
  return latest?.slug ?? null;
}

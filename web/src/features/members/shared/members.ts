/**
 * 高山市版: 議員の一覧（/members）と議員のページ（/members/<氏名>）の組み立て（DB は読まない。テストできるように分けてある）。
 *
 * - 議員の表と委員会の問いの索引は、生成物（members-data.generated.ts）から。一般質問・議案の名前・会期の名前は DB から
 * - コードとデータのずれを防ぐため、DB に無い会期の分は出さない。議案の id が DB に無い（公開されていない）議案も出さない
 * - DB に委員会の審査がある会期が、索引に入っていなければ、ページの下に断りの1行を出す
 * - 並びは議席番号の順。数で並べ替えない
 */
import type {
  MemberBillRow,
  MemberCommittee,
  MemberEntry,
  MemberQuestionRow,
  MemberReview,
  MemberSessionRow,
  MembersData,
} from "./types";

export const MEMBERS_TITLE = "議員";
export function membersIntro(
  count: number,
  termLabel: string,
  resignedCount = 0
): string {
  // 辞職した議員がいれば「在職した議員」と言い、その数を1文で（議員 第3段階）
  return resignedCount > 0
    ? `いまの任期（${termLabel}）に在職した議員${count}人です。うち${resignedCount}人は辞職しています。議席番号の順に並べています。`
    : `いまの任期（${termLabel}）の議員${count}人です。議席番号の順に並べています。`;
}

/**
 * 常任委員会の所属の期間。辞職した議員は、辞職の日より後まで続く所属の終わりを辞職の日で区切る
 * （例「令和8年5月〜令和8年8月17日」。議員 第3段階）。ほかの議員は前と同じ（月まで）
 */
export function committeePeriodLabel(
  c: Pick<MemberCommittee, "from" | "until">,
  resignedOn: string | null
): string {
  if (resignedOn && (c.until === null || c.until > resignedOn)) {
    return `${reiwaDate(c.from, false)}〜${reiwaDate(resignedOn)}`;
  }
  return periodLabel(c.from, c.until, false);
}

/** 辞職の印（日付だけ。理由は書かない）。例「令和8年8月17日 辞職」 */
export function resignedLabel(isoDate: string): string {
  return `${reiwaDate(isoDate)} 辞職`;
}

/** 断り書き（小さい字）。どの案でも出す2つ */
export const MEMBER_NOTES = [
  "数は、記録の発言を、このサイトがやり取りに分けて数えたものです。一括して審査された議案の問いは、まとまりで1回と数えています。",
  "本会議での質疑・討論は、この一覧に入っていません。それぞれの議案のページにあります。",
] as const;

/**
 * 役の説明の1文（案B。とまとさんが決めた。議員 第2段階）。
 * 記録と合うとき（議長だった期間に、その議員の一般質問が1つも無いとき）だけ出す
 */
export const MEMBER_ROLE_NOTE =
  "議長は本会議の、委員長は委員会の進行をする役で、入っている記録では、議長の間に一般質問をした議長はいません。";

export function memberNotes(
  data: Pick<MembersData, "chair_general_questions">
): string[] {
  return data.chair_general_questions === 0
    ? [...MEMBER_NOTES, MEMBER_ROLE_NOTE]
    : [...MEMBER_NOTES];
}

/** DB に委員会の審査があるのに、索引に入っていない会期の断り */
export function missingReviewNote(sessionName: string): string {
  return `（${sessionName}の委員会の問いは、まだこの一覧に入っていません）`;
}

export const DISCUSSION_MARK = "委員間討議で発言";
export const JOINT_MARK = "一括審査";

/** URL の氏名（符号化されていてもよい）→ 議員。表に無ければ null（ページは 404） */
export function findMember(
  data: MembersData,
  rawName: string
): MemberEntry | null {
  let name = rawName;
  try {
    name = decodeURIComponent(rawName);
  } catch {
    // 符号化の形が壊れているときは、そのままの字で探す（見つからなければ 404）
  }
  name = name.normalize("NFC");
  return data.members.find((m) => m.name === name) ?? null;
}

/** "2024-05-13" → "令和6年5月13日"。withDay が false なら "令和6年5月" */
export function reiwaDate(iso: string, withDay = true): string {
  const [y, m, d] = iso.split("-").map(Number);
  const head = `令和${y - 2018}年${m}月`;
  return withDay ? `${head}${d}日` : head;
}

/** "reiwa6-03-teireikai" → "令和6年3月"（形が違う slug はそのまま） */
export function sessionMonth(slug: string): string {
  const m = /^reiwa(\d+)-(\d{2})-/.exec(slug);
  return m ? `令和${Number(m[1])}年${Number(m[2])}月` : slug;
}

/** 会派の1つ：「創政・改革クラブ（令和5年6月〜令和7年3月の通告）」 */
export function partyLabel(p: MemberEntry["parties"][number]): string {
  const first = sessionMonth(p.sessions[0]);
  const last = sessionMonth(p.sessions[p.sessions.length - 1]);
  const range = first === last ? first : `${first}〜${last}`;
  return `${p.party}（${range}の通告）`;
}

/** 会派のうち、DB にある会期の通告の分だけ（会期が無くなった範囲は出さない） */
export function partiesInSessions(
  m: MemberEntry,
  slugs: Set<string>
): MemberEntry["parties"] {
  return m.parties.flatMap((p) => {
    const sessions = p.sessions.filter((s) => slugs.has(s));
    return sessions.length > 0 ? [{ party: p.party, sessions }] : [];
  });
}

/**
 * 一覧と議員のページの頭に出す会派。いまの会派（市の会派別名簿）があればそれ。
 * 辞職した議員は名簿に無いので、最後の通告のときの会派（DB にある会期の分から）。どちらも無ければ null
 */
export function currentParty(
  m: MemberEntry,
  slugs: Set<string>
): string | null {
  return m.party ?? latestParty(m, slugs);
}

/** 一覧に添える出典の1行の字（リンクはページの側で付ける）。例「会派は、市の会派別名簿（令和8年10月14日現在）による。」 */
export function partyRosterNote(
  roster: MembersData["party_roster"],
  hasResigned: boolean
): string {
  return `会派は、市の会派別名簿（${reiwaDate(roster.as_of)}現在）による。${hasResigned ? "辞職した議員は、最後の通告のときの会派。" : ""}`;
}

/** いちばん新しい通告の会派（DB にある会期の分から）。通告が無ければ null */
export function latestParty(m: MemberEntry, slugs: Set<string>): string | null {
  const ps = partiesInSessions(m, slugs);
  return ps.length > 0 ? ps[ps.length - 1].party : null;
}

export function periodLabel(
  from: string,
  until: string | null,
  withDay: boolean
): string {
  return `${reiwaDate(from, withDay)}〜${until ? reiwaDate(until, withDay) : ""}`;
}

/** いまの役（いちばん新しい選挙の結果で、次の選挙が無いもの）。無ければ null */
export function currentRole(m: MemberEntry): "議長" | "副議長" | null {
  return m.presiding.find((p) => p.until === null)?.role ?? null;
}

/** "2024年3月8日・2番目。A／B" → ["A","B"]。形が違えば、要約のまま1つ */
export function topicTitlesOf(summary: string | null): string[] {
  if (!summary) return [];
  const m = /^\d{4}年\d{1,2}月\d{1,2}日・\d+番目。(.*)$/.exec(summary);
  if (!m) return [summary];
  return m[1].split("／").filter((t) => t !== "");
}

/** 索引の問いのうち、DB にある会期の分だけ（一覧の数に使う。議案の id までは見ない） */
export function reviewsInSessions(
  m: MemberEntry,
  slugs: Set<string>
): MemberReview[] {
  return m.reviews.filter((r) => slugs.has(r.session));
}

/** 問い（参考人招致での問いも）をした議案か。問いが0で委員間討議で発言しただけの議案は false */
export function isAskedReview(r: MemberReview): boolean {
  return r.questions > 0 || r.hearing_questions > 0;
}

/**
 * 問いをした議案の数（一括審査は1件ずつ数える）と、問いの数（まとまりで1回）。
 * 問いが0で委員間討議で発言しただけの議案は、問いをした議案に数えず、discussionOnlyBillCount に数える
 */
export function reviewCounts(reviews: MemberReview[]): {
  billCount: number;
  questionCount: number;
  discussionOnlyBillCount: number;
} {
  const asked = reviews.filter(isAskedReview);
  return {
    billCount: asked.reduce((n, r) => n + r.bills.length, 0),
    questionCount: reviews.reduce((n, r) => n + r.questions, 0),
    discussionOnlyBillCount: reviews
      .filter((r) => !isAskedReview(r))
      .reduce((n, r) => n + r.bills.length, 0),
  };
}

/** 頭の数の行の、委員間討議だけで発言した議案の断り（0件なら出さない） */
export function discussionOnlyLabel(count: number): string | null {
  return count > 0
    ? `ほかに、問いはなく委員間討議で発言した議案 ${count}件`
    : null;
}

export type MemberListRow = {
  seat: number;
  name: string;
  /** 辞職の日（辞職した議員だけ） */
  resignedOn: string | null;
  party: string | null;
  role: "議長" | "副議長" | null;
  questionCount: number;
  reviewBillCount: number;
};

/** 一覧の行（議席番号の順のまま）。一般質問の回数は DB から数えたもの（氏名 → 回数） */
export function buildMemberListRows(
  data: MembersData,
  dbSessionSlugs: Set<string>,
  questionCountByName: Map<string, number>
): MemberListRow[] {
  return data.members.map((m) => ({
    seat: m.seat,
    name: m.name,
    resignedOn: m.resigned_on,
    party: currentParty(m, dbSessionSlugs),
    role: currentRole(m),
    questionCount: questionCountByName.get(m.name) ?? 0,
    reviewBillCount: reviewCounts(reviewsInSessions(m, dbSessionSlugs))
      .billCount,
  }));
}

export type MemberQuestionItem = {
  id: string;
  dateLabel: string;
  titles: string[];
};
export type MemberQuestionSession = {
  sessionName: string;
  items: MemberQuestionItem[];
};
export type MemberReviewRow = {
  bills: { id: string; number: string; name: string }[];
  questions: number;
  hearingQuestions: number;
  discussion: boolean;
  joint: boolean;
};
export type MemberReviewSession = {
  sessionName: string;
  committees: { name: string; rows: MemberReviewRow[] }[];
};

export type MemberPageView = {
  /** 通告のときの会派（DB にある会期の通告の分だけ） */
  parties: MemberEntry["parties"];
  questionCount: number;
  questionSessions: MemberQuestionSession[];
  reviewBillCount: number;
  reviewQuestionCount: number;
  /** 問いが0で委員間討議で発言しただけの議案の数（問いをした議案の数には入らない） */
  reviewDiscussionOnlyBillCount: number;
  reviewSessions: MemberReviewSession[];
  /** DB に委員会の審査があって、索引に入っていない会期の名前（新しい順） */
  missingReviewSessions: string[];
};

export type MemberPageInput = {
  /** DB の会期（並びは問わない） */
  sessions: MemberSessionRow[];
  /** DB の、その議員の一般質問（公開中） */
  questions: MemberQuestionRow[];
  /** DB の議案（公開中。索引の議案の id で読んだもの） */
  bills: MemberBillRow[];
  /** DB で委員会の審査が1件以上ある会期の id */
  reviewSessionIds: string[];
};

export function buildMemberPage(
  data: MembersData,
  member: MemberEntry,
  input: MemberPageInput
): MemberPageView {
  const byId = new Map(input.sessions.map((s) => [s.id, s]));
  const bySlug = new Map(
    input.sessions.filter((s) => s.slug).map((s) => [s.slug as string, s])
  );
  const newestFirst = (a: MemberSessionRow, b: MemberSessionRow) =>
    a.start_date < b.start_date ? 1 : a.start_date > b.start_date ? -1 : 0;

  // 一般質問：会期の新しい順。会期の中は日と順番の順
  const qBySession = new Map<string, MemberQuestionRow[]>();
  for (const q of input.questions) {
    if (!byId.has(q.council_session_id)) continue;
    const list = qBySession.get(q.council_session_id) ?? [];
    list.push(q);
    qBySession.set(q.council_session_id, list);
  }
  const questionSessions = [...qBySession.keys()]
    .map((id) => byId.get(id) as MemberSessionRow)
    .sort(newestFirst)
    .map((s) => ({
      sessionName: s.name,
      items: (qBySession.get(s.id) ?? [])
        .sort(
          (a, b) =>
            (a.question_date ?? "").localeCompare(b.question_date ?? "") ||
            a.question_order - b.question_order
        )
        .map((q) => ({
          id: q.id,
          dateLabel: q.question_date
            ? `${reiwaDate(q.question_date)}・${q.question_order}番目`
            : `${q.question_order}番目`,
          titles: topicTitlesOf(q.summary),
        })),
    }));
  const questionCount = questionSessions.reduce(
    (n, s) => n + s.items.length,
    0
  );

  // 委員会での問い：DB にある会期・議案だけ。索引の並び（会期の新しい順 → 委員会 → 議案番号）のまま
  const billById = new Map(input.bills.map((b) => [b.id, b]));
  const reviewSessions: MemberReviewSession[] = [];
  const kept: MemberReview[] = [];
  for (const r of member.reviews) {
    const s = bySlug.get(r.session);
    if (!s) continue;
    const bills = r.bills.flatMap((b) => {
      const row = billById.get(b.id);
      return row && row.council_session_id === s.id
        ? [{ id: b.id, number: b.number, name: row.name }]
        : [];
    });
    if (bills.length === 0) continue;
    kept.push({
      ...r,
      bills: bills.map((b) => ({ id: b.id, number: b.number })),
    });
    let sv = reviewSessions[reviewSessions.length - 1];
    if (!sv || sv.sessionName !== s.name) {
      sv = { sessionName: s.name, committees: [] };
      reviewSessions.push(sv);
    }
    let cv = sv.committees[sv.committees.length - 1];
    if (!cv || cv.name !== r.committee) {
      cv = { name: r.committee, rows: [] };
      sv.committees.push(cv);
    }
    cv.rows.push({
      bills,
      questions: r.questions,
      hearingQuestions: r.hearing_questions,
      discussion: r.discussion,
      joint: r.bills.length > 1,
    });
  }
  const counts = reviewCounts(kept);

  const covered = new Set(data.covered_sessions);
  const missingReviewSessions = input.reviewSessionIds
    .map((id) => byId.get(id))
    .filter(
      (s): s is MemberSessionRow => !!s && !!s.slug && !covered.has(s.slug)
    )
    .sort(newestFirst)
    .map((s) => s.name);

  return {
    parties: partiesInSessions(member, new Set(bySlug.keys())),
    questionCount,
    questionSessions,
    reviewBillCount: counts.billCount,
    reviewQuestionCount: counts.questionCount,
    reviewDiscussionOnlyBillCount: counts.discussionOnlyBillCount,
    reviewSessions,
    missingReviewSessions,
  };
}

/** 索引の、その議員の議案の id（DB で名前を引く） */
export function reviewBillIds(member: MemberEntry): string[] {
  return [...new Set(member.reviews.flatMap((r) => r.bills.map((b) => b.id)))];
}

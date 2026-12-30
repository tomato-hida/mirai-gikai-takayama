/**
 * 高山市版: 議案ごとの委員会の審査（bill_committee_reviews）。
 * review の形は takayama/scripts/convert_sessions.py の build_committee_review が作るもの。
 */

export type CommitteeRelated = {
  speaker: string;
  speaker_is_member: boolean;
  quote: string;
};

export type CommitteePoint = {
  no: number;
  text: string;
  missing: string | null;
  count: number;
  questioners: string[];
  related: CommitteeRelated[];
  /** 論点整理の回が2つある一括審査（令和7年6月の議第63・68・69号）だけ：この論点の回（ronten_rounds の番号。1から） */
  round?: number;
  /** 別の委員会の論点整理の回がある議案（令和6年12月の議第100号）だけ：この論点を出した論点整理の回の委員会 */
  committee?: string;
};

/** 論点整理の回（論点整理の回が2つある一括審査だけ） */
export type CommitteeRontenRound = {
  /** 論点整理の日（"2025-06-05"） */
  date: string;
  /** その回で論点整理をした議案 */
  bills: string[];
  /** その回の委員長のまとめの全文 */
  sources: string[];
  /** 別の委員会の論点整理の回がある議案（令和6年12月の議第100号）だけ：その回の委員会（1つ目の回は審査の委員会） */
  committee?: string;
  /**
   * 回ごとに本会議の質疑の言葉が違うとき（令和6年12月の議第106号・議第100号）だけ：その回の本会議の質疑の言葉。
   * 言葉が記録に無い回は null
   */
  honkaigi_shitsugi?: string | null;
};

export type CommitteeExchange = {
  no: number;
  questioner: string;
  /**
   * 記録の見出しの肩書（委員・副委員長）。委員長は、副委員長が進行している間に委員長が問いをした所だけ
   * （令和5年6月の総務環境 議第55号の262行。2026-12-18）
   */
  questioner_title: "委員" | "副委員長" | "委員長";
  points: number[];
  question: string;
  question_is_quote: boolean;
  /**
   * date は、審査の日と別の日の委員会での答弁だけが持つ（"2025-12-17"。令和7年12月の議第111号：
   * 審査のあとの委員会で答弁を訂正した）。ほかの答弁は項目が無い
   */
  answers: CommitteeAnswer[];
  untouched: { asked: string[]; answered: string[] } | null;
  /**
   * 質疑の途中の委員長の言葉（9月から。記録の文字のまま）。無いやり取りは項目が無い。
   * after は答弁のあとの委員長の言葉（3月の議第28号から）。
   * before_answer は問いのあと・答弁の前、between は2つの答弁のあいだの言葉（令和7年9月の認第1号から）。
   * between は after_answer（その言葉より前にある答弁の数。1から）を持つ
   */
  chair?: {
    position: "before" | "during" | "after" | "before_answer" | "between";
    after_answer?: number;
    text: string;
  }[];
  /** 区切りを持つ議案（3月の議第28号）だけ：区切りの no。このとき no は議案を通した番号 */
  part?: number;
  /** 区切りを持つ議案だけ：区切りの中の番号（1から） */
  part_no?: number;
  /** 連合審査会の議案（令和6年12月の議第100号）だけ：問いをした委員の委員会 */
  questioner_committee?: string;
  /**
   * どの議案についての問いかの札（令和5年12月の指定管理者の一括審査2つ。2026-12-18）。議案番号の配列（まとまりの順）。
   * 問いか答弁に議案番号か施設の名前が出ているやり取りだけが持つ。札の無いやり取りと、ほかの審査は項目が無い
   */
  about_bills?: string[];
};

/**
 * 答弁。role は理事者の役職。請願の審査（令和5年6月の請願第1号。2026-12-18）だけ、role は答えた人の種類
 * （「請願者（参考人）」「紹介議員」）で、紹介議員は speaker（議員の氏名）を持つ。請願者は名前を持たない
 */
export type CommitteeAnswer = {
  role: string;
  summary: string;
  date?: string;
  speaker?: string;
};

/** 請願の審査の、答えた人の種類（話し手の札） */
export const PETITIONER_ROLE = "請願者（参考人）";
export const INTRODUCER_ROLE = "紹介議員";

/** 答えの無い発言・問い（請願の審査だけ）。委員は氏名、請願者は「請願者（参考人）」 */
export type CommitteePetitionUnanswered = {
  speaker: string;
  speaker_is_member: boolean;
};

/**
 * 請願の審査（令和5年6月の福祉文教 請願第1号。2026-12-18、令和5年 第11段階）。答えるのは理事者でなく、
 * 紹介議員と、参考人として招かれた請願者。委員長の言葉は記録の字のまま、説明・問い・答え・委員の発言は要約。行番号は持たない
 */
export type CommitteePetition = {
  /** 委員会の採決の結果（「採択」「不採択」） */
  result: string;
  /** 紹介議員の氏名（この委員会の委員） */
  introducers: string[];
  /** 参考人招致の回 */
  hearing: {
    date: string;
    /** 始めの委員長の言葉（記録の字のまま。請願者の氏名が出る行は持たない） */
    opening: string[];
    /** 請願者の説明の要約 */
    explanation: { role: string; summary: string };
    /** 委員の問いと、請願者・紹介議員の答え（記録の順）。質疑の数（exchange_count）には入れない */
    exchanges: {
      no: number;
      questioner: string;
      questioner_title: "委員" | "副委員長";
      question: string;
      answers: CommitteeAnswer[];
    }[];
    /** 答えの無い発言（話し手だけ） */
    unanswered: CommitteePetitionUnanswered[];
    /** 終わりの委員長の言葉（記録の字のまま） */
    closing: string[];
  };
  /** 2回目の論点整理の回の、委員の発言の要約（委員長の言葉は ronten_rounds の2つ目の回） */
  ronten_more_statements: { no: number; speaker: string; summary: string }[];
  /** 審査の日の、始めの委員長の言葉（記録の字のまま。行の中の文） */
  opening: string[];
  /** 審査の日の、答えの無い問い（話し手だけ）。質疑の数（exchange_count）に入る */
  unanswered: CommitteePetitionUnanswered[];
  /** 質疑を終える委員長の言葉（記録の字のまま） */
  close: string;
};

/** 審査の区切り（3月の議第28号。委員長が述べた審査の方法のとおり、款ごとの区切り） */
export type CommitteePart = {
  no: number;
  /** 区切りの名前（委員長の言葉のまま） */
  label: string;
  /** 審査の日（"2026-03-16"） */
  date: string;
  /** 区切りの初めに説明した理事者の役職（記録の順。説明が無い区切りは空） */
  explainers: string[];
  exchange_count: number;
  questioners: string[];
  /** 質疑が無い区切り（令和7年3月の議第40号の区切り7）だけ：質疑を終える委員長の言葉 */
  no_question?: string;
};

export type CommitteeDiscussionStatement =
  | {
      no: number;
      speaker: string;
      summary: string;
      /**
       * 話し手の肩書（副委員長の ○ の発言だけ。令和5年9月から。2026-12-18）。委員の発言は項目が無い。
       * 前からの会期（令和5年12月〜令和8年9月）の委員間討議は、副委員長の発言でも項目が無い
       */
      speaker_title?: "副委員長";
    }
  /** 委員間討議の途中や終わりの委員長の言葉（3月の予算決算 議第29・33号から。記録の文字のまま。番号は無い） */
  | { chair: true; text: string };

/**
 * 討議をするかを起立で決めた所（令和5年9月の議第83号・認第1号・認第5号から。2026-12-18）。
 * 委員の発言は要約、委員長の言葉と起立の行（起立を求めた言葉・〔賛成者起立〕・結果の言葉）は記録の字のまま。行番号は持たない
 */
export type CommitteeProposal = {
  /** 委員の発言の要約と、委員長の言葉を記録の順に */
  statements: CommitteeDiscussionStatement[];
  /** 起立を求めた言葉、〔賛成者起立〕、結果の言葉（記録の順。終わりが結果の言葉） */
  standing: string[];
  /** held は討議をした、not_held はしなかった（discussion.held と同じ） */
  result: "held" | "not_held";
};

export type CommitteeReviewBody = {
  /** 一括審査のまとまりの議案番号（1件だけの議案は、その1件だけ） */
  joint_bills: string[];
  honkaigi_shitsugi: string | null;
  /** 論点整理での委員長のまとめの全文 */
  ronten_sources: string[];
  discussion: {
    held: boolean;
    /** 始めの委員長の言葉（討議が無い議案は「…委員間討議を省略します。」） */
    quotes: string[];
    statements: CommitteeDiscussionStatement[];
    closing: string | null;
    /** 討議をするかを起立で決めた議案（令和5年9月の議第83号・認第1号・認第5号から）だけ。ほかは項目が無い */
    proposal?: CommitteeProposal;
  };
  /** 採決の結果の委員長の言葉（起立採決は2つ） */
  results: string[];
  /**
   * 採決のあとの理事者の発言（令和7年3月の産業建設 議第32〜34号から）。役職と要約。無い議案は空。
   * 古い行（この項目が入る前に入れた行）は項目が無いことがある
   */
  after?: { role: string; summary: string }[];
  points: CommitteePoint[];
  /** 論点が無い議案は持たない（「論点のほか」も無い） */
  other?: { count: number; questioners: string[] };
  exchanges: CommitteeExchange[];
  /** 質疑が0問の議案だけ：「質疑はないようですので…質疑を終わります」の委員長の言葉（6月の議第45号） */
  no_question?: string;
  /** 論点整理の回が無い委員会（予算決算特別委員会）だけ false。常任委員会は持たない */
  has_ronten?: false;
  /** 区切りを持つ議案（3月の議第28号）だけ：委員長が述べた審査の方法（全文） */
  method?: string;
  /** 区切りを持つ議案だけ：審査の区切り（記録の順） */
  parts?: CommitteePart[];
  /**
   * 論点整理の回が2つある一括審査（令和7年6月の議第63・68・69号）だけ：回ごとの日・議案・まとめ（回の順）。
   * このとき ronten_sources は、どの回のまとめも回の順につないだもの
   */
  ronten_rounds?: CommitteeRontenRound[];
  /**
   * 議案の結果でない採決がある議案（令和6年12月の議第100号の継続審査の採決）だけ：results と同じ並びで、
   * 議案の結果でない採決の種類（「継続審査の採決」）。議案の結果（原案の採決）は null
   */
  result_kinds?: (string | null)[];
  /**
   * 連合審査会で説明と質疑をした議案（令和6年12月の議第100号）だけ：連合審査会の名前と日、
   * 委員会の審査の日の委員長の言葉（説明を省いた言葉・質疑が無かった言葉。記録の文字のまま）。
   * このとき exchanges は連合審査会のやり取り
   */
  rengou?: {
    name: string;
    date: string;
    skipped_explanation: string;
    no_question_words: string;
  };
  /**
   * 閉会中の継続審査になった議案（令和6年9月の議第97・98号）だけ：本会議で継続審査に決した日と言葉、
   * 委員長が継続審査であることを述べた日と言葉、本会議の採決の日・会期の名前・言葉（記録の字のまま）
   */
  keizoku?: {
    decision: { date: string; text: string };
    chair_words: { date: string; text: string }[];
    vote: { date: string; session: string; text: string };
  };
  /** 採決のあとの委員長の言葉（令和6年9月の議第97・98号・議第91号・認第1号から。ある議案だけ）。記録の字のまま、記録の順 */
  chair_after?: string[];
  /** 採決のあとの協議（令和6年3月の議第39号から。ある議案だけ） */
  after_vote?: CommitteeAfterVote;
  /**
   * どの議案についての問いかの札がある一括審査（令和5年12月の指定管理者の2つ。2026-12-18）だけ。
   * labels は、まとまりの議案それぞれの件名のかっこの中（「飛騨たかね工房　ほか2施設」。まとまりの順）、
   * tagged は、札のあるやり取りの札を記録の順に並べたもの（議案ごとの数を数えるため）
   */
  about_bills?: CommitteeAboutBills;
  /** 請願の審査（令和5年6月の請願第1号。2026-12-18）だけ。ほかは項目が無い */
  petition?: CommitteePetition;
};

/** どの議案についての問いかの札（review の about_bills） */
export type CommitteeAboutBills = {
  labels: Record<string, string>;
  tagged: string[][];
};

/**
 * 採決のあとの協議（令和6年3月の予算決算 議第39号：起立採決のあと、委員会が決議などの扱いを協議した所と、翌日の委員長の意見と市長の言葉。
 * 令和5年9月の産業建設 議第103号：採決のあと、委員会としての要望・意見を決め、同じ日に委員長が理事者に述べた所）。
 * 委員長の言葉・決まったこと・理事者への言葉・翌日の言葉は記録の字のまま、発言は要約。行番号は持たない
 */
export type CommitteeAfterVote = {
  /** 採決の前に、委員長が採決のあとに協議すると述べた言葉（記録の字のまま。無い議案は空） */
  announced: string[];
  /** 協議の始めの委員長の言葉 */
  opening: string;
  /** 発言の要約（委員は氏名、委員でない人は役職）と、委員長の言葉を記録の順に */
  statements: (
    | {
        no: number;
        speaker: string;
        speaker_is_member: boolean;
        summary: string;
        /** 話し手の肩書（副委員長の ○ の発言だけ。令和5年9月の議第103号から）。委員の発言と委員でない人は項目が無い */
        speaker_title?: "副委員長";
      }
    | { chair: true; text: string }
  )[];
  /** 決まったこと（記録の字のまま。〔「異議なし」と呼ぶ者あり〕の行も） */
  decided: string[];
  /** 同じ日に委員長が理事者に述べた言葉（令和5年9月の議第103号から。記録の字のまま）。無い議案は項目が無い */
  conveyed?: { date: string; words: string[] };
  /** 翌日の委員会のはじめの言葉（日と、役職ごとの記録の字。令和6年3月の議第39号）。無い議案（議第103号）は項目が無い */
  next_day?: { date: string; words: { role: string; text: string }[] };
};

/** DB の1行（画面に要る列だけ。search_text は取らない） */
export type CommitteeReviewRecord = {
  committee_name: string;
  ronten_date: string | null;
  shinsa_dates: string[];
  review: CommitteeReviewBody;
};

/** 画面用の形 */
export type CommitteePointRow = {
  label: string;
  missing: string | null;
  /** 質疑の数（0なら、幅の狭い画面で「質疑：」の飾りを出さない） */
  count: number;
  countLabel: string;
  questioners: string;
  related: { speaker: string; quote: string }[];
  /** 論点整理の回が2つある一括審査だけ：「令和7年6月5日（議第63号）」。ほかは null */
  round: string | null;
};

/** 論点の表の、委員会ごとのまとまり（別の委員会の論点整理の回がある議案だけ。令和6年12月の議第100号） */
export type CommitteePointGroup = {
  /** 「産業建設委員会の論点整理から」 */
  heading: string;
  points: CommitteePointRow[];
};

export type CommitteeExchangeView = {
  /** React の key（議案を通した番号。区切りを持たない議案は no と同じ） */
  key: number;
  /** 画面に出す番号（区切りを持つ議案は、区切りの中の番号） */
  no: number;
  /** 「水野千惠子委員」「益田大輔副委員長」 */
  questioner: string;
  /** 連合審査会の議案だけ：問いをした委員の委員会の札（「産業建設委員会」）。ほかは null */
  questionerCommittee: string | null;
  /**
   * どの議案についての問いかの札（札がある一括審査の、札のあるやり取りだけ）。ほかは null。
   * self は、いま見ている議案についての問い（目立つ色）。ほかの議案についての問いは控えめな色
   */
  aboutBills: { label: string; self: boolean } | null;
  pointLabels: string[];
  question: string;
  /**
   * dateNote は、別の日の委員会での答弁だけ（「令和7年12月17日の委員会での答弁」）。ほかは null。
   * 請願の審査の答え（請願者・紹介議員）だけ petition: true と、紹介議員の名前の札 name（「坂下美千代委員」。請願者は空）
   */
  answers: {
    role: string;
    summary: string;
    dateNote: string | null;
    petition?: true;
    name?: string;
  }[];
  untouched: { asked: string; answered: string } | null;
  /** 問いの要約の上に出す委員長の言葉（「委員長（問いの前に）：「…」」） */
  chairBefore: string[];
  /** 問いの要約の下・答弁の上に出す委員長の言葉（「委員長（問いの途中で）：「…」」） */
  chairDuring: string[];
  /** 問いの要約の下・最初の答弁の上に出す委員長の言葉（「委員長（答弁の前に）：「…」」。令和7年9月の認第1号から） */
  chairBeforeAnswer: string[];
  /**
   * 2つの答弁のあいだに出す委員長の言葉（「委員長（答弁の途中で）：「…」」。令和7年9月の認第1号から）。
   * afterAnswer は、その言葉より前に出す答弁の数（1から）
   */
  chairBetween: { afterAnswer: number; line: string }[];
  /** 答弁の下に出す委員長の言葉（「委員長（答弁のあとに）：「…」」。3月の議第28号から） */
  chairAfter: string[];
};

/** 区切りの表の1行 */
export type CommitteePartRow = {
  no: number;
  /** 下の区切りの見出しの id（表の区切りの名前から飛ぶ先） */
  anchorId: string;
  label: string;
  dateLabel: string;
  /** 説明した人の役職を「、」でつないだもの。説明が無い区切りは「説明なし」 */
  explainers: string;
  countLabel: string;
  questioners: string;
};

/** 質疑の所の、区切りごとのまとまり */
export type CommitteeExchangeGroup = {
  no: number;
  anchorId: string;
  /** 「議第28号　区切り1　第８款消防費（令和8年3月16日）　21問」 */
  heading: string;
  exchanges: CommitteeExchangeView[];
  /** 質疑が無い区切りだけ：見出しの下に出す2行（質疑が0問の議案と同じ） */
  noQuestionLines: string[] | null;
};

export type CommitteeReviewView = {
  committeeName: string;
  summaryLines: string[];
  /** 欄の注記（常任委員会は4文、論点整理の回が無い委員会は2文） */
  notes: readonly string[];
  /** 論点整理での委員長のまとめ（「」に入れたもの） */
  rontenSources: string[];
  /** 論点整理の回が2つある一括審査だけ：回ごとのまとめ（見出しは「令和7年6月5日（議第63号）」）。ほかは null */
  rontenSourceGroups: { heading: string; sources: string[] }[] | null;
  /** 論点の表に「論点整理の回」の列を出すか（論点整理の回が2つある一括審査だけ true） */
  hasPointRounds: boolean;
  /** 論点が無い議案は false（論点の表を出さない） */
  hasPoints: boolean;
  points: CommitteePointRow[];
  /** 別の委員会の論点整理の回がある議案（議第100号）だけ：論点を委員会ごとに分けたもの（番号は通し）。ほかは null */
  pointGroups: CommitteePointGroup[] | null;
  other: { countLabel: string; questioners: string } | null;
  exchangesLabel: string;
  /**
   * どの議案についての問いかの札がある一括審査だけ：質疑の欄の頭の短い説明と、その議案についての問いの数の1行
   * （数の行は、いま見ている議案が分かるときだけ）。ほかは null
   */
  aboutBillsIntro: { note: string; countLine: string | null } | null;
  exchanges: CommitteeExchangeView[];
  /** 区切りを持つ議案だけ：「委員長が述べた審査の方法：「…」」 */
  methodLine: string | null;
  /** 区切りを持つ議案だけ：区切りの表 */
  partRows: CommitteePartRow[] | null;
  /** 区切りを持つ議案だけ：質疑を区切りごとに分けたもの（exchanges と同じやり取りを、区切りの順に） */
  exchangeGroups: CommitteeExchangeGroup[] | null;
  /** 質疑が0問の議案だけ：質疑の所に出す2行（畳まない） */
  noQuestionLines: string[] | null;
  /** 採決のあとの理事者の発言（ある議案だけ）。結果の下に出す */
  after: { heading: string; note: string; lines: string[] } | null;
  /** 採決のあとの協議がある議案（令和6年3月の議第39号）だけ。結果のすぐ下に出す。ほかは null */
  afterVote: {
    /** 「委員長（採決の前に）：「…」「…」」。言葉が無いときは null */
    announcedLine: string | null;
    /** 小さい札（「採決のあとの協議」） */
    badge: string;
    /** 見出し：始めの委員長の言葉を「」で */
    heading: string;
    statements: (
      | { no: number; speaker: string; summary: string }
      | { chair: true; text: string }
    )[];
    decidedHeading: string;
    /** 決まったこと：委員長の言葉は「」で、〔…〕の行は記録の字のまま */
    decidedLines: string[];
    /** 同じ日に委員長が理事者に述べた言葉がある議案（議第103号）だけ：見出し「委員長から理事者へ（同じ日）」と、言葉を「」で。ほかは null */
    conveyed: { heading: string; lines: string[] } | null;
    /** 翌日の言葉がある議案（議第39号）だけ：「令和6年3月22日の委員会のはじめに」。ほかは null（塊を出さない） */
    nextDayHeading: string | null;
    /** 「委員長：「…」「…」」「市長：「…」「…」」（続く同じ役職の言葉は1行に）。翌日の言葉が無い議案は空 */
    nextDayLines: string[];
  } | null;
  /**
   * 討議をするかを起立で決めた議案（令和5年9月の議第83号・認第1号・認第5号から）だけ：委員間討議の塊のすぐ上の「委員間討議の申出」の塊。
   * ほかは null
   */
  proposal: {
    heading: string;
    /** 見出しの下の小さい1文 */
    note: string;
    statements: (
      | { no: number; speaker: string; summary: string }
      | { chair: true; text: string }
    )[];
    /** 「起立：「…」〔賛成者起立〕「…」」 */
    standingLine: string;
  } | null;
  /** 請願の審査（令和5年6月の請願第1号）だけ：塊を記録の日の順に。ほかは null（画面は前のまま） */
  petition: CommitteePetitionView | null;
  /** 委員間討議があった議案だけ */
  discussion: {
    label: string;
    /** 委員の発言の要約と、委員長の言葉（「委員長：「…」」）を記録の順に */
    statements: (
      | { no: number; speaker: string; summary: string }
      | { chair: true; text: string }
    )[];
    closing: string | null;
  } | null;
  sourceText: string;
};

/** 委員長の言葉や委員の発言の行（請願の審査の塊の中） */
export type CommitteePetitionStatementView =
  | { no: number; speaker: string; summary: string }
  | { chair: true; text: string };

/** 請願の審査の画面の形（塊は記録の日の順） */
export type CommitteePetitionView = {
  /** 「論点整理（令和5年6月6日）」と委員長の言葉（「」で） */
  ronten: { heading: string; sources: string[] } | null;
  /** 参考人招致の回 */
  hearing: {
    heading: string;
    /** 見出しの下の小さい2文 */
    note: string;
    /** 「委員長：「…」「…」」 */
    openingLine: string;
    explanation: { label: string; summary: string };
    exchangesLabel: string;
    exchanges: CommitteeExchangeView[];
    /** 答えの無い発言（見出しと話し手の札）。無ければ null */
    unanswered: { heading: string; speakers: string[] } | null;
    closingLine: string;
  };
  /** 2回目の論点整理の回：委員長の言葉（「」で）と、委員の発言の要約 */
  secondRonten: {
    heading: string;
    sources: string[];
    statements: { no: number; speaker: string; summary: string }[];
  } | null;
  /** 紹介議員への質疑（審査の日） */
  questioning: {
    heading: string;
    openingLine: string;
    exchangesLabel: string;
    exchanges: CommitteeExchangeView[];
    unanswered: { heading: string; speakers: string[] } | null;
    closeLine: string;
  };
  /** 採決：見出し、結果の札、記録の行（委員長の言葉は「」で、〔…〕の行は字のまま） */
  vote: { heading: string; badge: string; lines: string[] };
};

/** 一覧（/sessions/<slug>/committee-reviews）の1行。数の列と見出しだけ（review は引かない） */
export type CommitteeReviewListRecord = {
  billId: string;
  billNumber: string;
  /** やさしい版の見出し（版を切り替えても、やさしい版のまま） */
  title: string;
  committeeName: string;
  committeeOrder: number;
  rontenDate: string | null;
  shinsaDates: string[];
  exchangeCount: number;
  pointCount: number;
  noQuestionPointCount: number;
  untouchedCount: number;
  /** 一括審査のまとまりの鍵（1件だけの議案は null） */
  jointKey: string | null;
  discussionStatementCount: number;
  /** 審査の区切りの数（区切りを持たない議案は 0） */
  partCount: number;
  /**
   * 連合審査会で説明と質疑をした議案（令和6年12月の議第100号）だけ：連合審査会の名前。ほかは null。
   * 古いテストのデータなど、項目が無いときは連合審査会でないと読む
   */
  rengouName?: string | null;
  /**
   * 閉会中の継続審査になった議案（令和6年9月の議第97・98号）だけ true。論点整理と審査の日は会期の外の日なので、
   * 委員会の見出しの日には入れず、行に出す。項目が無いときは継続審査でないと読む
   */
  keizoku?: boolean;
  /**
   * どの議案についての問いかの札がある一括審査（令和5年12月の指定管理者の2つ）だけ：review の about_bills.tagged
   * （札のあるやり取りの札を記録の順に）。ほかは null。項目が無いときは札が無いと読む
   */
  aboutBillsTagged?: string[][] | null;
  /**
   * 討議をするかを起立で決めた議案（令和5年9月の議第83号・認第1号・認第5号から）だけ：review の discussion.proposal.result。
   * ほかは null。項目が無いときは、討議をするかを起立で決めていないと読む
   */
  proposalResult?: "held" | "not_held" | null;
  /** 採決のあとの協議がある議案（令和6年3月の議第39号・令和5年9月の議第103号）だけ true。項目が無いときは無いと読む */
  afterVote?: boolean;
  /**
   * 請願の審査（令和5年6月の請願第1号。2026-12-18）だけ：委員会の採決の結果（review の petition.result）と、
   * 参考人招致のやり取りの数（請願者への問い・紹介議員への問い。review の petition.hearing.exchanges から数える）。
   * ほかは null。項目が無いときは請願の審査でないと読む
   */
  petition?: {
    result: string;
    hearingPetitionerCount: number;
    hearingIntroducerCount: number;
  } | null;
};

/** 一覧の、委員会ごとのまとまり（画面用の形） */
export type CommitteeReviewListGroup = {
  committeeName: string;
  /** 委員会の見出しの下の「○件・○問」の件（議案の数。一括審査の議案も1件ずつ） */
  billCount: number;
  /** 同じく問（一括審査のまとまりは1回だけ数える） */
  exchangeTotal: number;
  /** 「論点整理：令和8年3月3日　審査：令和8年3月11日　4件・40問」 */
  summaryLine: string;
  /** summaryLine を「　」で分ける前の、折れないひとかたまりずつ */
  summaryParts: string[];
  /** 表の1行。一括審査のまとまりは1行（bills に議案番号の順で並ぶ） */
  rows: {
    key: string;
    bills: { billId: string; billNumber: string; title: string }[];
    joint: boolean;
    discussion: boolean;
    /** 連合審査会で説明と質疑をした議案の行だけ true（「連合審査会」の札） */
    rengou: boolean;
    /** 閉会中の継続審査の議案の行だけ：その行の論点整理と審査の日（「論点整理：令和6年10月11日　審査：令和6年10月18日」）。ほかは null */
    keizokuDates: string | null;
    /** 請願の審査の行だけ：種類の札（「請願の審査」）と結果（「結果：不採択」）。ほかの行は項目が無い */
    petition?: { label: string; result: string };
    exchangeLabel: string;
    pointLabel: string;
    untouchedLabel: string;
  }[];
};

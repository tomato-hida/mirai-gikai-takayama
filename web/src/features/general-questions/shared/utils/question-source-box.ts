/**
 * 高山市版: 一般質問の詳細ページの、下の枠（説明の文・出典の行・リンク）の中身（2026-12-12）。
 * 市議会事務局の回答（2026-12-11）に合わせ、出典を「一般質問通告書」「会議録」と書き、
 * 通告書の PDF と会議録検索システムへのリンクを出す。
 *
 * 出典の URL（通告書の PDF）が無い質問は、前のまま（説明の文と「<議会の名前> 公式サイトを見る」だけ）。
 */

export const NOTE_WITH_ANSWERS =
  "質問の項目は、議会が公表した通告によります。答弁は、会議録をもとに、答弁した人が述べたことを要約したものです。正確な発言は、会議録で確かめてください。";
export const NOTE_WITHOUT_ANSWERS =
  "質問の項目は、議会が公表した通告によります。答弁は、会議録が公開されたあとに掲載します。";
/** 出典の URL が無い質問の、答弁があるときの説明の文（前のまま） */
export const NOTE_WITH_ANSWERS_NO_SOURCE =
  "質問の項目は、議会が公表した通告によります。答弁は、会議録をもとに、答弁した人が述べたことを要約したものです。正確な発言は、公式会議録をご確認ください。";

export const NOTICE_LINK_LABEL = "一般質問通告書を見る";
export const MINUTES_LINK_LABEL = "会議録検索システムを見る";

export interface QuestionSourceLink {
  href: string;
  label: string;
}

export interface QuestionSourceBox {
  note: string;
  /** 出典の行。出典の URL が無い質問では null */
  sourceLine: string | null;
  links: QuestionSourceLink[];
}

export function buildQuestionSourceBox(input: {
  hasAnswers: boolean;
  councilName: string;
  /** 会期の名前（例：令和8年第5回定例会（9月定例会））。分からなければ null */
  sessionName: string | null;
  /** 通告書の PDF の URL（安全なものだけ） */
  sourceUrl: string | null;
  /** 会議録検索システムの URL（安全なものだけ。空なら null） */
  minutesSearchUrl: string | null;
  /** 出典の URL が無いときに出す、議会の公式サイトの URL（安全なものだけ） */
  councilBaseUrl: string | null;
}): QuestionSourceBox | null {
  const { hasAnswers, councilName, sessionName, sourceUrl, minutesSearchUrl } =
    input;

  if (!sourceUrl) {
    if (!input.councilBaseUrl) return null;
    return {
      note: hasAnswers ? NOTE_WITH_ANSWERS_NO_SOURCE : NOTE_WITHOUT_ANSWERS,
      sourceLine: null,
      links: [
        {
          href: input.councilBaseUrl,
          label: `${councilName} 公式サイトを見る`,
        },
      ],
    };
  }

  const head = [councilName, sessionName, "一般質問通告書"]
    .filter((x): x is string => Boolean(x))
    .join(" ");
  const links: QuestionSourceLink[] = [
    { href: sourceUrl, label: NOTICE_LINK_LABEL },
  ];
  if (hasAnswers && minutesSearchUrl) {
    links.push({ href: minutesSearchUrl, label: MINUTES_LINK_LABEL });
  }
  return {
    note: hasAnswers ? NOTE_WITH_ANSWERS : NOTE_WITHOUT_ANSWERS,
    sourceLine: `出典：${head}${hasAnswers ? "、会議録" : ""}`,
    links,
  };
}

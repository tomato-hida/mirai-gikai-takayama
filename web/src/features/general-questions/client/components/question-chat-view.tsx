import {
  ChatBubbleAnswer,
  ChatBubbleQuestion,
} from "@/components/chat/chat-bubbles";
import type {
  GeneralQuestionExchange,
  GeneralQuestionTopic,
} from "../../shared/types";

interface QuestionChatViewProps {
  topics: GeneralQuestionTopic[];
}

/**
 * 高山市版: 大項目の中で「小項目の質問 → その答弁（答えた人ごと）」を交互に並べる。
 * 再質問への答弁は役職のあとに（再質問への答弁）と付ける。
 * 答弁の無い小項目（会議録に見当たらない・ほかの小項目でまとめて答えている）は note を出す。
 */
function ExchangeList({ exchanges }: { exchanges: GeneralQuestionExchange[] }) {
  return (
    <>
      {exchanges.map((ex, j) => (
        <div key={`${ex.question}-${j}`} className="flex flex-col gap-3">
          <ChatBubbleQuestion text={ex.question} />
          {ex.answers.map((a, k) => (
            <ChatBubbleAnswer
              key={`${a.answerer_role}-${k}`}
              text={a.answer_summary}
              role={
                a.kind === "re"
                  ? `${a.answerer_role}（再質問への答弁）`
                  : a.answerer_role
              }
              name=""
            />
          ))}
          {ex.answers.length === 0 && ex.note && (
            <p className="text-xs text-mirai-text-secondary text-center">
              {ex.note}
            </p>
          )}
        </div>
      ))}
    </>
  );
}

export function QuestionChatView({ topics }: QuestionChatViewProps) {
  return (
    <div className="flex flex-col gap-8">
      {topics.map((topic, i) => (
        <div key={`${topic.title}-${i}`} className="flex flex-col gap-3">
          <p className="text-center text-xs font-medium text-mirai-text-secondary bg-mirai-surface-muted rounded-full px-3 py-1 mx-auto">
            {topic.title}
          </p>
          {topic.exchanges && topic.exchanges.length > 0 ? (
            <ExchangeList exchanges={topic.exchanges} />
          ) : (
            <>
              <ChatBubbleQuestion text={topic.question_summary} />
              {/* 高山市版: 答弁が空（通告だけのデータ）のときは答弁の吹き出しを出さない */}
              {topic.answer_summary.trim() !== "" && (
                <ChatBubbleAnswer
                  text={topic.answer_summary}
                  role={topic.answerer_role}
                  name={topic.answerer_name}
                />
              )}
            </>
          )}
        </div>
      ))}
    </div>
  );
}

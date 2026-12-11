import { Bot, RotateCcw } from "lucide-react";
import { AnswerSources } from "./answer-sources";
import { QuickQuestions } from "./quick-questions";
import type { Turn } from "./use-chat";

type ReplyActions = {
  isPending: boolean;
  onRetry: (turn: Turn) => void;
};

function AssistantReply({
  turn,
  isPending,
  onRetry,
}: ReplyActions & { turn: Turn }) {
  const reply = turn.reply;
  if (reply.kind === "pending") {
    return <p className="pending">Javob qidirilyapti…</p>;
  }

  if (reply.kind === "error") {
    return (
      <div className="reply-body">
        <p className="reply-label">So‘rovda xato</p>
        <p className="answer-text">{reply.message}</p>
        <button
          type="button"
          className="retry"
          disabled={isPending}
          onClick={() => onRetry(turn)}
        >
          <RotateCcw size={15} aria-hidden="true" /> Qayta urinish
        </button>
      </div>
    );
  }

  const answer = reply.answer;
  return (
    <div className="reply-body">
      <p className="reply-label">Yordamchi</p>
      <p className="answer-text">{answer.answer}</p>
      <AnswerSources sources={answer.sources} />
      {answer.usage ? (
        <details className="token-usage">
          <summary>Token sarfi</summary>
          <p>Kirish (kontekst) — {answer.usage.input_tokens.toLocaleString("uz-UZ")} token</p>
          <p>Model javobi — {answer.usage.output_tokens.toLocaleString("uz-UZ")} token</p>
          <p>Jami — {answer.usage.total_tokens.toLocaleString("uz-UZ")} token</p>
          <small>Qayta urinish bo‘lsa, uning tokenlari ham hisobga kiradi.</small>
        </details>
      ) : (
        <p className="token-unavailable">Token sarfi ma’lumoti mavjud emas.</p>
      )}
    </div>
  );
}

export function ChatLog({
  turns,
  isPending,
  showSuggestions,
  onRetry,
  onSelectQuestion,
}: ReplyActions & { turns: Turn[]; showSuggestions: boolean; onSelectQuestion: (question: string) => void }) {
  return (
    <div className="chat-log" role="log" aria-label="Suhbat xabarlari">
      {turns.length === 0 && showSuggestions ? (
        <div className="empty-state">
          <span className="empty-icon">
            <Bot size={25} aria-hidden="true" />
          </span>
          <h3>Qurilmangiz haqida so‘rang</h3>
          <p>Model kodini kiriting yoki quyidagi savollardan birini tanlang.</p>
          <QuickQuestions onSelect={onSelectQuestion} />
        </div>
      ) : (
        <ol className="turns">
          {turns.map((turn) => (
            <li className="turn" key={turn.id}>
              <p className="user-question">
                <span className="sr-only">Siz: </span>
                {turn.question}
              </p>
              <div className="assistant-reply">
                <span className="assistant-icon">
                  <Bot size={19} aria-hidden="true" />
                </span>
                <AssistantReply
                  turn={turn}
                  isPending={isPending}
                  onRetry={onRetry}
                />
              </div>
            </li>
          ))}
        </ol>
      )}
    </div>
  );
}

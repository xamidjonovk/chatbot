import { Bot, Pencil, RotateCcw } from "lucide-react";
import { AnswerSources } from "./answer-sources";
import type { AnswerStatus } from "./contract";
import { QuickQuestions } from "./quick-questions";
import type { Turn } from "./use-chat";

const REPLY_LABEL: Record<AnswerStatus, string> = {
  found: "Yordamchi",
  needs_model: "Model kodi kerak",
  not_found: "Yordamchi",
};

type ReplyActions = {
  isPending: boolean;
  onRetry: (turn: Turn) => void;
  onRevise: (question: string) => void;
};

function AssistantReply({
  turn,
  isPending,
  onRetry,
  onRevise,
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
      <p className="reply-label">{REPLY_LABEL[answer.status]}</p>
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
      {answer.status === "needs_model" ? (
        <button
          type="button"
          className="retry"
          onClick={() => onRevise(turn.question)}
        >
          <Pencil size={15} aria-hidden="true" /> Savolni tahrirlash
        </button>
      ) : null}
    </div>
  );
}

export function ChatLog({
  turns,
  isPending,
  onRetry,
  onRevise,
}: ReplyActions & { turns: Turn[] }) {
  return (
    <div className="chat-log" role="log" aria-label="Suhbat xabarlari">
      {turns.length === 0 ? (
        <div className="empty-state">
          <span className="empty-icon">
            <Bot size={25} aria-hidden="true" />
          </span>
          <h3>Qurilmangiz haqida so‘rang</h3>
          <p>Model kodini kiriting yoki quyidagi savollardan birini tanlang.</p>
          <QuickQuestions onSelect={onRevise} />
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
                  onRevise={onRevise}
                />
              </div>
            </li>
          ))}
        </ol>
      )}
    </div>
  );
}

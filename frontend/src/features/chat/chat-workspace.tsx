"use client";

import { ArrowUp, Headset, Plus } from "lucide-react";
import {
  type FormEvent,
  type KeyboardEvent,
  type ReactNode,
  useEffect,
  useRef,
  useState,
} from "react";
import { ChatLog } from "./chat-log";
import { QUESTION_MAX_LENGTH } from "./contract";
import { QuickQuestions } from "./quick-questions";
import { useChat } from "./use-chat";

export function ChatWorkspace({ intro }: { intro: ReactNode }) {
  const [draft, setDraft] = useState("");
  const { turns, isPending, send, reset } = useChat();
  const input = useRef<HTMLTextAreaElement>(null);
  const end = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (turns.length > 0) end.current?.scrollIntoView({ block: "nearest" });
  }, [turns]);

  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const question = draft.trim();
    if (isPending || !question || question.length > QUESTION_MAX_LENGTH) return;
    setDraft("");
    void send(question);
  }

  function onQuestionKey(event: KeyboardEvent<HTMLTextAreaElement>) {
    if (
      event.key === "Enter" &&
      !event.shiftKey &&
      !event.nativeEvent.isComposing
    ) {
      event.preventDefault();
      event.currentTarget.form?.requestSubmit();
    }
  }

  function selectQuestion(question: string) {
    setDraft(question);
    input.current?.focus();
  }

  function startOver() {
    reset();
    selectQuestion("");
  }

  return (
    <>
      <header className="site-header">
        <a href="#question" className="skip-link">
          Savol yozishga o‘tish
        </a>
        <div className="site-header-inner wrap">
          <div className="brand">
            <span className="brand-icon">
              <Headset size={23} aria-hidden="true" />
            </span>
            <span>
              <strong>Artel servis</strong>
              <small>FAQ yordamchisi</small>
            </span>
          </div>
          <button className="new-chat" type="button" onClick={startOver}>
            <Plus size={17} aria-hidden="true" /> Yangi suhbat
          </button>
        </div>
      </header>

      <main>
        <section
          className="hero workspace-shell"
          data-enter=""
          aria-labelledby="page-title"
        >
          <div className="workspace wrap">
            <div className="main-column">
              {intro}

              <div
                className="chat app-frame"
                role="region"
                aria-label="Artel servis bilan suhbat"
              >
                <ChatLog
                  turns={turns}
                  isPending={isPending}
                  onRetry={(turn) => void send(turn.question, turn.id)}
                  onRevise={selectQuestion}
                />
                <div ref={end} />
                <form
                  className="composer"
                  onSubmit={submit}
                  aria-label="Savol yuborish"
                >
                  <label className="question-label" htmlFor="question">
                    Savolingiz
                  </label>
                  <div className="composer-input">
                    <textarea
                      ref={input}
                      id="question"
                      name="question"
                      value={draft}
                      maxLength={QUESTION_MAX_LENGTH}
                      rows={2}
                      onChange={(event) => setDraft(event.target.value)}
                      onKeyDown={onQuestionKey}
                      placeholder="Masalan, HD-316FN necha litr?"
                    />
                    <button
                      className="send-button"
                      type="submit"
                      disabled={isPending || !draft.trim()}
                      aria-label="Savolni yuborish"
                    >
                      <span>Yuborish</span>
                      <ArrowUp size={18} strokeWidth={2.6} aria-hidden="true" />
                    </button>
                  </div>
                  <div className="composer-hint">
                    <span>Aniq javob uchun model kodini kiriting</span>
                    <span>
                      {draft.length}/{QUESTION_MAX_LENGTH}
                    </span>
                  </div>
                </form>
              </div>
            </div>
            <QuickQuestions onSelect={selectQuestion} />
          </div>
        </section>
      </main>
    </>
  );
}

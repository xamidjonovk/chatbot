"use client";

import { ArrowUp, Plus, Sparkles, X } from "lucide-react";
import { type FormEvent, type KeyboardEvent, useEffect, useRef, useState } from "react";
import { ChatLog } from "./chat-log";
import { QUESTION_MAX_LENGTH } from "./contract";
import { useChat } from "./use-chat";

function RobotFace() {
  return (
    <span className="robot-face" aria-hidden="true">
      <span className="robot-antenna" />
      <span className="robot-visor"><i /><i /></span>
    </span>
  );
}

export function ChatWorkspace() {
  const [draft, setDraft] = useState("");
  const [open, setOpen] = useState(false);
  const { turns, isPending, send, reset } = useChat();
  const dialog = useRef<HTMLDialogElement>(null);
  const launcher = useRef<HTMLButtonElement>(null);
  const input = useRef<HTMLTextAreaElement>(null);
  const transcript = useRef<HTMLDivElement>(null);

  useEffect(() => {
    const log = transcript.current;
    if (open && log && turns.length) log.scrollTop = log.scrollHeight;
  }, [open, turns]);

  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const question = draft.trim();
    if (isPending || !question || question.length > QUESTION_MAX_LENGTH) return;
    setDraft("");
    void send(question);
  }

  function onQuestionKey(event: KeyboardEvent<HTMLTextAreaElement>) {
    if (event.key === "Enter" && !event.shiftKey && !event.nativeEvent.isComposing) {
      event.preventDefault();
      event.currentTarget.form?.requestSubmit();
    }
  }

  function selectQuestion(question: string) {
    setDraft(question);
    input.current?.focus();
  }

  return (
    <>
      <button type="button" className="chat-launcher" aria-haspopup="dialog" aria-controls="artel-chat"
        aria-expanded={open} aria-label="Artel AI chatini ochish" ref={launcher}
        onClick={() => {
          dialog.current?.showModal();
          setOpen(true);
        }}>
        <RobotFace />
        <span className="launcher-label">AI yordamchi</span>
      </button>
      <dialog className="chat-dialog" id="artel-chat" ref={dialog} aria-labelledby="chat-title"
        onClose={() => {
          setOpen(false);
          launcher.current?.focus({ preventScroll: true });
        }}>
        <header className="chat-header">
          <span className="chat-avatar"><RobotFace /></span>
          <div className="chat-identity">
            <h2 id="chat-title">Artel yordamchisi</h2>
            <p><Sparkles size={13} aria-hidden="true" /> Mahsulot va servis savollari</p>
          </div>
          <button type="button" className="icon-control" aria-label="Yangi suhbat" title="Yangi suhbat"
            disabled={!turns.length && !draft} onClick={() => {
              reset();
              selectQuestion("");
            }}><Plus size={21} aria-hidden="true" /></button>
          <button type="button" className="icon-control" aria-label="Chatni yopish" autoFocus
            onClick={() => dialog.current?.close()}><X size={20} aria-hidden="true" /></button>
        </header>
        <div className="chat-transcript" ref={transcript}>
          <ChatLog turns={turns} isPending={isPending}
            onRetry={(turn) => void send(turn.question, turn.id)} onSelectQuestion={selectQuestion} />
        </div>
        <form className="composer" onSubmit={submit} aria-label="Savol yuborish">
          <label className="sr-only" htmlFor="question">Savolingiz</label>
          <div className="composer-input">
            <textarea ref={input} id="question" name="question" value={draft} maxLength={QUESTION_MAX_LENGTH} rows={2}
              onChange={(event) => setDraft(event.target.value)} onKeyDown={onQuestionKey} placeholder="Savolingizni yozing…" />
            <button className="send-button" type="submit" disabled={isPending || !draft.trim()} aria-label="Savolni yuborish">
              <ArrowUp size={20} strokeWidth={2.5} aria-hidden="true" />
            </button>
          </div>
          <div className="composer-hint">
            <span>Aniqroq javob uchun model kodini yozing.</span>
            <span>{draft.length}/{QUESTION_MAX_LENGTH}</span>
          </div>
        </form>
      </dialog>
    </>
  );
}

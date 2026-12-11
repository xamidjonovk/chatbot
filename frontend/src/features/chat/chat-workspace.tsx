"use client";

import { ArrowUp, Mic, Phone, Plus, Sparkles, Square, X } from "lucide-react";
import { type FormEvent, type KeyboardEvent, useEffect, useRef, useState } from "react";
import { products } from "@/features/catalog/products";
import { CallPanel } from "@/features/speech/call-panel";
import { useVoice } from "@/features/speech/use-voice";
import type { VoicePhase } from "@/features/speech/voice-conversation";
import { ChatLog } from "./chat-log";
import { QUESTION_MAX_LENGTH } from "./contract";
import { useChat } from "./use-chat";

const VOICE_STATUS: Record<VoicePhase, string> = {
  opening: "Mikrofon va nutq modeli tayyorlanmoqda…",
  listening: "Tinglanmoqda…",
  transcribing: "Savol matnga aylantirilmoqda…",
  answering: "Javob qidirilyapti…",
  synthesizing: "Ovozli javob tayyorlanmoqda…",
  speaking: "Yordamchi gapiryapti…",
};
const CATALOG_MODELS = products.map((product) => product.model);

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
  const voice = useVoice(async (question, signal) => {
    const answer = await send(question, { signal });
    if (!answer) return;
    return {
      text: answer.answer,
      modelCodes: [...CATALOG_MODELS, ...answer.sources.map((source) => source.model)],
    };
  }, QUESTION_MAX_LENGTH);
  const call = voice.session?.mode === "call" ? voice.session : null;
  const isRecording = voice.session?.phase === "listening";
  const textLocked = isPending || !!voice.session;
  const micLabel = voice.session?.mode === "message"
    ? (isRecording ? "Yozuvni yuborish" : "Ovozli so‘rovni bekor qilish")
    : "Ovozli savol yozish";
  const dialog = useRef<HTMLDialogElement>(null);
  const launcher = useRef<HTMLButtonElement>(null);
  const input = useRef<HTMLTextAreaElement>(null);
  const callButton = useRef<HTMLButtonElement>(null);
  const transcript = useRef<HTMLDivElement>(null);

  useEffect(() => {
    const log = transcript.current;
    if (open && log && turns.length) log.scrollTop = log.scrollHeight;
  }, [open, turns]);

  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const question = draft.trim();
    if (textLocked || !question || question.length > QUESTION_MAX_LENGTH) return;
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
      <dialog className="chat-dialog" id="artel-chat" data-call={!!call} ref={dialog} aria-labelledby="chat-title"
        onClose={() => {
          voice.stop();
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
            disabled={!turns.length && !draft && !voice.session} onClick={() => {
              voice.stop();
              reset();
              selectQuestion("");
            }}><Plus size={21} aria-hidden="true" /></button>
          <button type="button" className="icon-control" aria-label="Chatni yopish" autoFocus
            onClick={() => dialog.current?.close()}><X size={20} aria-hidden="true" /></button>
        </header>
        {call && (
          <CallPanel phase={call.phase} status={VOICE_STATUS[call.phase]} connectedAt={call.connectedAt}
            notice={voice.notice} onEnd={() => {
              voice.stop();
              requestAnimationFrame(() => callButton.current?.focus());
            }} />
        )}
        <div className="chat-transcript" ref={transcript}>
          <ChatLog turns={turns} isPending={textLocked} showSuggestions={!call}
            onRetry={(turn) => void send(turn.question, { retryId: turn.id })} onSelectQuestion={selectQuestion} />
        </div>
        {!call && <form className="composer" onSubmit={submit} aria-label="Savol yuborish">
          <div role="status" className="voice-status">
            {voice.session && <span>{VOICE_STATUS[voice.session.phase]}</span>}
            {voice.notice && <span className="voice-notice">{voice.notice}</span>}
          </div>
          <label className="sr-only" htmlFor="question">Savolingiz</label>
          <div className="composer-input">
            <textarea ref={input} id="question" name="question" value={draft} maxLength={QUESTION_MAX_LENGTH} rows={2}
              onChange={(event) => setDraft(event.target.value)} onKeyDown={onQuestionKey} placeholder="Savolingizni yozing…" />
            <button type="button" className="icon-control voice-mic" aria-label={micLabel} title={micLabel}
              data-recording={isRecording} disabled={isPending && !voice.session}
              onClick={() => {
                if (!voice.session) void voice.start("message");
                else if (isRecording) voice.finish();
                else voice.stop();
              }}>
              {voice.session ? <Square size={17} aria-hidden="true" /> : <Mic size={20} aria-hidden="true" />}
            </button>
            <button className="send-button" type="submit" disabled={textLocked || !draft.trim()} aria-label="Savolni yuborish">
              <ArrowUp size={20} strokeWidth={2.5} aria-hidden="true" />
            </button>
          </div>
          <div className="composer-footer">
            <button type="button" className="start-call" ref={callButton} disabled={textLocked}
              onClick={() => void voice.start("call")}>
              <Phone size={16} aria-hidden="true" /> Ovozli qo‘ng‘iroq
            </button>
            <span>{draft.length}/{QUESTION_MAX_LENGTH}</span>
          </div>
        </form>}
      </dialog>
    </>
  );
}

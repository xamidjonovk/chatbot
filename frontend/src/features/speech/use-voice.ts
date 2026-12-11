"use client";

import { useEffect, useRef, useState } from "react";
import { LocalRecognizer } from "./local-recognizer";
import { LocalSynthesizer } from "./local-synthesizer";
import type { SpokenAnswer } from "./spoken-answer";
import { runVoiceConversation, type VoiceMode, type VoicePhase } from "./voice-conversation";

type Session = { mode: VoiceMode; phase: VoicePhase; connectedAt?: number };

export function useVoice(
  ask: (question: string, signal: AbortSignal) => Promise<SpokenAnswer | undefined>,
  questionLimit: number,
) {
  const [session, setSession] = useState<Session | null>(null);
  const [notice, setNotice] = useState("");
  const recognizer = useRef<LocalRecognizer | null>(null);
  const synthesizer = useRef<LocalSynthesizer | null>(null);
  const controller = useRef<AbortController | null>(null);
  const finishRecording = useRef<(() => void) | undefined>(undefined);

  useEffect(() => () => {
    controller.current?.abort();
    recognizer.current?.close();
    synthesizer.current?.close();
  }, []);

  function stop() {
    const current = controller.current;
    controller.current = null;
    finishRecording.current = undefined;
    current?.abort();
    setSession(null);
    setNotice("");
  }

  async function start(mode: VoiceMode) {
    if (controller.current) return;
    if (!navigator.mediaDevices?.getUserMedia || !window.AudioContext || !window.Worker) {
      setNotice("Ovozli suhbat uchun saytni HTTPS yoki localhost orqali oching.");
      return;
    }

    const operation = new AbortController();
    controller.current = operation;
    setSession({ mode, phase: "opening" });
    setNotice("");
    let connectedAt: number | undefined;

    try {
      if (!synthesizer.current?.available) synthesizer.current = new LocalSynthesizer();
      if (!recognizer.current?.available) recognizer.current = new LocalRecognizer();
      await runVoiceConversation({
        mode,
        signal: operation.signal,
        recognizer: recognizer.current,
        synthesizer: synthesizer.current,
        ask,
        questionLimit,
        onPhase(phase, finish) {
          if (controller.current !== operation) return;
          finishRecording.current = finish;
          if (mode === "call" && phase === "listening") connectedAt ??= performance.now();
          setSession({ mode, phase, connectedAt });
        },
        onNotice: setNotice,
      });
    } catch (error) {
      if (!operation.signal.aborted) {
        setNotice(error instanceof Error && !(error instanceof DOMException)
          ? error.message
          : "Ovozli suhbatni boshlab bo‘lmadi. Qayta urinib ko‘ring.");
      }
    } finally {
      if (controller.current === operation && !operation.signal.aborted) {
        controller.current = null;
        finishRecording.current = undefined;
        setSession(null);
      }
    }
  }

  return { session, notice, start, stop, finish: () => finishRecording.current?.() };
}

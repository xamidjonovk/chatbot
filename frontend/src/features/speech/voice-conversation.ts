import type { LocalRecognizer } from "./local-recognizer";
import type { LocalSynthesizer } from "./local-synthesizer";
import { prepareSpokenAnswer, type SpokenAnswer } from "./spoken-answer";

export type VoiceMode = "message" | "call";
export type VoicePhase = "opening" | "listening" | "transcribing" | "answering" | "synthesizing" | "speaking";

type Conversation = {
  mode: VoiceMode;
  signal: AbortSignal;
  recognizer: Pick<LocalRecognizer, "ready" | "listen">;
  synthesizer: Pick<LocalSynthesizer, "warm" | "speak">;
  ask: (question: string, signal: AbortSignal) => Promise<SpokenAnswer | undefined>;
  questionLimit: number;
  onPhase: (phase: VoicePhase, finish?: () => void) => void;
  onNotice: (message: string) => void;
};

function microphoneError(error: unknown) {
  if (error instanceof DOMException && ["NotAllowedError", "SecurityError"].includes(error.name)) {
    return new Error("Ovozli suhbat uchun brauzerda mikrofonga ruxsat bering.");
  }
  return new Error("Mikrofonni ochib bo‘lmadi. Qurilma ulanganini tekshiring.");
}

export async function runVoiceConversation({
  mode, signal, recognizer, synthesizer, ask, questionLimit, onPhase, onNotice,
}: Conversation) {
  const context = new AudioContext();
  let stream: MediaStream | undefined;
  let closed = false;

  const stopTracks = () => stream?.getTracks().forEach((track) => track.stop());
  const release = () => {
    if (closed) return;
    closed = true;
    stopTracks();
    void context.close().catch(() => {});
  };
  signal.addEventListener("abort", release, { once: true });

  try {
    const resumed = context.resume();
    const capture = navigator.mediaDevices.getUserMedia({
      audio: { channelCount: 1, echoCancellation: true, noiseSuppression: true },
    }).then((microphone) => {
      stream = microphone;
      // A permission prompt can complete after the user has already ended the call.
      if (closed) stopTracks();
      else stream.getAudioTracks().forEach((track) => { track.enabled = false; });
      return microphone;
    }, (error: unknown) => { throw microphoneError(error); });

    synthesizer.warm();
    const [microphone] = await Promise.all([
      capture, resumed, context.audioWorklet.addModule("/speech/local/assets/stt/microphone.js"), recognizer.ready,
    ]);
    signal.throwIfAborted();

    let pendingQuestion: Promise<string> | undefined;
    do {
      if (!microphone.getAudioTracks().some((track) => track.readyState === "live")) {
        throw new Error("Mikrofon aloqasi uzildi.");
      }
      const question = await (pendingQuestion ?? recognizer.listen(context, microphone, mode === "call", signal, {
        onStart: (finish) => onPhase("listening", finish),
        onFinish: () => onPhase("transcribing"),
      }));
      pendingQuestion = undefined;
      signal.throwIfAborted();
      if (mode === "message") stopTracks();

      if (!question) {
        if (mode === "message") onNotice("Nutq aniqlanmadi. Qayta yozib ko‘ring.");
        continue;
      }
      if (question.length > questionLimit) {
        onNotice(`Savol ${questionLimit} belgidan oshdi. Qisqaroq savol bering.`);
        continue;
      }

      onNotice("");
      onPhase("answering");
      const answer = await ask(question, signal);
      signal.throwIfAborted();
      if (answer) {
        onPhase("synthesizing");
        if (mode === "message") {
          await synthesizer.speak(prepareSpokenAnswer(answer), context, signal, () => onPhase("speaking"));
          continue;
        }

        const speech = new AbortController();
        const listening = new AbortController();
        let interrupted = false;
        let playbackFinished = false;
        let finishListening: (() => void) | undefined;
        pendingQuestion = recognizer.listen(context, microphone, true,
          AbortSignal.any([signal, listening.signal]), {
            onStart: (finish) => { finishListening = finish; },
            onFinish: () => {
              if (interrupted || playbackFinished) onPhase("transcribing");
            },
            onSpeech: () => {
              interrupted = true;
              speech.abort();
              onPhase("listening", finishListening);
            },
          });
        const playback = synthesizer.speak(prepareSpokenAnswer(answer), context,
          AbortSignal.any([signal, speech.signal]), () => onPhase("speaking"));
        try {
          await Promise.race([
            playback.catch((error) => { if (!speech.signal.aborted || signal.aborted) throw error; }),
            pendingQuestion.then(() => { if (!interrupted) speech.abort(); }),
          ]);
          signal.throwIfAborted();
          playbackFinished = true;
          if (!interrupted) onPhase("listening", finishListening);
        } catch (error) {
          speech.abort();
          listening.abort();
          await pendingQuestion.catch(() => {});
          throw error;
        }
      }
    } while (mode === "call" && !signal.aborted);
  } finally {
    signal.removeEventListener("abort", release);
    release();
  }
}

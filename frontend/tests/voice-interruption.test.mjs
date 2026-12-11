import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";
import test from "node:test";
import ts from "typescript";

const spokenUrl = new URL("../src/features/speech/spoken-answer.ts", import.meta.url);
const conversationUrl = new URL("../src/features/speech/voice-conversation.ts", import.meta.url);
const transpile = (source) => ts.transpileModule(source, {
  compilerOptions: { module: ts.ModuleKind.ESNext, target: ts.ScriptTarget.ES2022 },
}).outputText;
const asModule = (source) => `data:text/javascript;base64,${Buffer.from(source).toString("base64")}`;
const spoken = asModule(transpile(await readFile(spokenUrl, "utf8")));
const conversation = transpile(await readFile(conversationUrl, "utf8"))
  .replace('"./spoken-answer"', JSON.stringify(spoken));
const { runVoiceConversation } = await import(asModule(conversation));

test("caller interrupts playback and the captured question is sent", async () => {
  const previousAudioContext = globalThis.AudioContext;
  const previousNavigator = Object.getOwnPropertyDescriptor(globalThis, "navigator");
  const controller = new AbortController();
  const questions = [];
  const phases = [];
  let currentListener;
  let playbackStopped = false;
  const track = { enabled: false, readyState: "live", stop() { this.readyState = "ended"; } };
  const stream = { getTracks: () => [track], getAudioTracks: () => [track] };

  globalThis.AudioContext = class {
    audioWorklet = { addModule: async () => {} };
    resume() { return Promise.resolve(); }
    close() { return Promise.resolve(); }
  };
  Object.defineProperty(globalThis, "navigator", {
    configurable: true,
    value: { mediaDevices: { getUserMedia: async () => stream } },
  });

  const recognizer = {
    ready: Promise.resolve(),
    listen(_context, _stream, _continuous, signal, controls) {
      controls.onStart(() => {});
      return new Promise((resolve, reject) => {
        currentListener = { controls, resolve };
        signal.addEventListener("abort", () => reject(signal.reason), { once: true });
      });
    },
  };
  const synthesizer = {
    warm() {},
    speak(_text, _context, signal, onPlaying) {
      onPlaying();
      return new Promise((_resolve, reject) => {
        signal.addEventListener("abort", () => {
          playbackStopped = true;
          reject(signal.reason);
        }, { once: true });
      });
    },
  };

  try {
    const call = runVoiceConversation({
      mode: "call", signal: controller.signal, recognizer, synthesizer, questionLimit: 500,
      async ask(question) {
        questions.push(question);
        if (questions.length === 2) controller.abort();
        return { text: "Javob", modelCodes: [] };
      },
      onPhase: (phase) => phases.push(phase), onNotice() {},
    });
    await new Promise((resolve) => setTimeout(resolve, 0));
    currentListener.resolve("Birinchi savol");
    await new Promise((resolve) => setTimeout(resolve, 0));
    assert.equal(phases.at(-1), "speaking");
    currentListener.controls.onSpeech();
    assert.equal(playbackStopped, true);
    assert.equal(phases.at(-1), "listening");
    currentListener.resolve("Ikkinchi savol");
    await assert.rejects(call, { name: "AbortError" });
    assert.deepEqual(questions, ["Birinchi savol", "Ikkinchi savol"]);
    assert.equal(track.readyState, "ended");
  } finally {
    globalThis.AudioContext = previousAudioContext;
    if (previousNavigator) Object.defineProperty(globalThis, "navigator", previousNavigator);
    else delete globalThis.navigator;
  }
});

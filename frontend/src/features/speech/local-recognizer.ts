type Word = { text: string; join?: boolean };
type RecognitionEvent =
  | { type: "commit" | "replace"; words: Word[] }
  | { type: "partial"; open: Word[]; tail: Word[] };
type WorkerMessage =
  | { type: "ready" | "done" }
  | { type: "events"; events: RecognitionEvent[] }
  | { type: "error"; message: string };

function appendWords(text: string, words: Word[]) {
  for (const word of words) {
    if (text && !word.join && !word.text.startsWith("\n") && !text.endsWith("\n")) text += " ";
    text += word.text;
  }
  return text;
}

export class LocalRecognizer {
  private readonly worker = new Worker("/speech/local/assets/stt/recognizer.js");
  private readonly lifetime = new AbortController();
  private closed = false;
  readonly ready: Promise<void>;

  constructor() {
    const worker = this.worker;
    this.ready = new Promise<void>((resolve, reject) => {
      const timer = setTimeout(failed, 120_000);
      const events = new AbortController();
      const options = { signal: events.signal };

      function cleanup() {
        clearTimeout(timer);
        events.abort();
      }

      function failed() {
        cleanup();
        reject(new Error("Nutqni tanish modeli yuklanmadi. Qayta urinib ko‘ring."));
      }

      worker.addEventListener("error", failed, options);
      worker.addEventListener("message", ({ data }: MessageEvent<WorkerMessage>) => {
        if (data.type === "error") failed();
        if (data.type === "ready") {
          cleanup();
          resolve();
        }
      }, options);
      this.lifetime.signal.addEventListener("abort", failed, options);
    }).catch((error) => {
      this.close();
      throw error;
    });
    worker.addEventListener("error", () => this.close());
  }

  get available() {
    return !this.closed;
  }

  close() {
    if (this.closed) return;
    this.closed = true;
    this.worker.terminate();
    this.lifetime.abort();
  }

  listen(
    context: AudioContext,
    stream: MediaStream,
    continuous: boolean,
    signal: AbortSignal,
    controls: { onStart: (finish: () => void) => void; onFinish: () => void; onSpeech?: () => void },
  ) {
    signal.throwIfAborted();
    const worker = this.worker;
    const source = context.createMediaStreamSource(stream);
    const input = new AudioWorkletNode(context, "speech-input", { numberOfOutputs: 0 });
    const tracks = stream.getAudioTracks();

    return new Promise<string>((resolve, reject) => {
      const listeners = new AbortController();
      const options = { signal: listeners.signal };
      let transcript = "";
      let finishing = false;
      let speechDetected = false;
      let finishTimeout: ReturnType<typeof setTimeout> | undefined;
      const turnTimeout = setTimeout(finish, 45_000);

      function cleanup() {
        clearTimeout(turnTimeout);
        clearTimeout(finishTimeout);
        listeners.abort();
        source.disconnect();
        input.port.close();
        input.disconnect();
        tracks.forEach((track) => { track.enabled = false; });
      }

      const fail = (error: unknown) => {
        cleanup();
        this.close();
        reject(error);
      };

      function finish() {
        if (finishing) return;
        finishing = true;
        controls.onFinish();
        input.port.postMessage("finish");
        finishTimeout = setTimeout(() => fail(new Error("Ovoz yozuvini yakunlab bo‘lmadi.")), 15_000);
      }

      signal.addEventListener("abort", () => fail(signal.reason), options);
      worker.addEventListener("error", () => fail(new Error("Nutqni tanish uzildi.")), options);
      for (const track of tracks) {
        track.addEventListener("ended", () => fail(new Error("Mikrofon aloqasi uzildi.")), options);
      }
      worker.addEventListener("message", ({ data }: MessageEvent<WorkerMessage>) => {
        if (data.type === "events") {
          let committed = false;
          for (const event of data.events) {
            const words = event.type === "partial" ? [...event.open, ...event.tail] : event.words;
            if (!speechDetected && words.some((word) => /[\p{L}\p{N}]/u.test(word.text))) {
              speechDetected = true;
              controls.onSpeech?.();
            }
            if (event.type === "commit") {
              transcript = appendWords(transcript, event.words);
              committed ||= event.words.length > 0;
            } else if (event.type === "replace") {
              transcript = appendWords("", event.words);
            }
          }
          // TinyASR commits a completed utterance after checking the Silero VAD pause.
          if (continuous && committed) finish();
        } else if (data.type === "done") {
          cleanup();
          resolve(transcript.trim());
        } else if (data.type === "error") {
          fail(new Error("Ovozni matnga aylantirib bo‘lmadi."));
        }
      }, options);

      input.port.onmessage = ({ data }: MessageEvent<Float32Array<ArrayBuffer> | null>) => {
        if (data) worker.postMessage({ type: "audio", samples: data }, [data.buffer]);
        else worker.postMessage({ type: "stop" });
      };
      input.onprocessorerror = () => fail(new Error("Mikrofon oqimini o‘qib bo‘lmadi."));

      try {
        worker.postMessage({ type: "start", language: "uz-Latn" });
        tracks.forEach((track) => { track.enabled = true; });
        source.connect(input);
        controls.onStart(finish);
      } catch (error) {
        fail(error);
      }
    });
  }
}

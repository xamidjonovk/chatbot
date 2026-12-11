type SpeechEvent =
  | { id: number; type: "chunk"; samples: Float32Array<ArrayBuffer>; rate: number }
  | { id: number; type: "done" | "error" };

export class LocalSynthesizer {
  private readonly worker = new Worker("/speech/tts-worker.js");
  private closed = false;
  private nextId = 0;

  constructor() {
    this.worker.addEventListener("error", () => this.close());
  }

  get available() {
    return !this.closed;
  }

  close() {
    this.closed = true;
    this.worker.terminate();
  }

  warm() {
    this.worker.postMessage({ type: "warm" });
  }

  speak(text: string, context: AudioContext, signal: AbortSignal, onPlaying: () => void) {
    signal.throwIfAborted();
    const unavailable = "Ovozli javobni ijro etib bo‘lmadi. Javob matni chatda bor.";
    if (this.closed) throw new Error(unavailable);

    const worker = this.worker;
    const id = ++this.nextId;
    return new Promise<void>((resolve, reject) => {
      const listeners = new AbortController();
      const options = { signal: listeners.signal };
      const playing = new Set<AudioBufferSourceNode>();
      let playhead = 0;
      let done = false;
      let timeout = setTimeout(failed, 120_000);

      function cleanup() {
        listeners.abort();
        clearTimeout(timeout);
        for (const source of playing) {
          source.onended = null;
          source.stop();
          source.disconnect();
        }
        playing.clear();
      }

      function failed() {
        cleanup();
        worker.postMessage({ type: "cancel", id });
        reject(signal.aborted ? signal.reason : new Error(unavailable));
      }

      function finishIfDrained() {
        if (!done || playing.size) return;
        cleanup();
        resolve();
      }

      function schedule(samples: Float32Array<ArrayBuffer>, rate: number) {
        if (!samples.length) return;
        const buffer = context.createBuffer(1, samples.length, rate);
        buffer.copyToChannel(samples, 0);
        const source = context.createBufferSource();
        source.buffer = buffer;
        source.connect(context.destination);
        source.onended = () => {
          source.disconnect();
          playing.delete(source);
          finishIfDrained();
        };
        const start = Math.max(playhead, context.currentTime + 0.06);
        source.start(start);
        playing.add(source);
        if (!playhead) onPlaying();
        playhead = start + buffer.duration;
      }

      signal.addEventListener("abort", failed, options);
      worker.addEventListener("error", failed, options);
      worker.addEventListener("message", ({ data }: MessageEvent<SpeechEvent>) => {
        if (data.id !== id) return;
        if (data.type === "error") {
          failed();
          return;
        }
        clearTimeout(timeout);
        // Once chunks arrive, bound stalls without limiting the total reply length.
        timeout = setTimeout(failed, 30_000);
        try {
          if (data.type === "chunk") schedule(data.samples, data.rate);
          else if (!playhead) failed();
          else {
            done = true;
            clearTimeout(timeout);
            timeout = setTimeout(failed, (Math.max(0, playhead - context.currentTime) + 15) * 1_000);
            finishIfDrained();
          }
        } catch {
          failed();
        }
      }, options);
      worker.postMessage({ type: "speak", id, text });
    });
  }
}

import { open } from "node:fs/promises";
import { extname, resolve } from "node:path";
import { Readable } from "node:stream";

const allowedAssets = new Set([
  "LICENSE-tinyasr.txt",
  "assets/stt/recognizer.js",
  "assets/stt/microphone.js",
  "assets/tts/tts-text.mjs",
  "assets/stt/tinyasr.wasm",
  "assets/stt/stt.tzf",
  "assets/stt/silero_vad.onnx",
  "assets/tts/bundle.json",
  "assets/tts/tokenizer.json",
  "assets/tts/pocket_text.js",
  "assets/tts/pocket_tts.js",
  "assets/tts/flow_lm_main_int8.onnx",
  "assets/tts/flow_lm_flow_int8.onnx",
  "assets/tts/text_conditioner_int8.onnx",
  "assets/tts/mimi_decoder_int8.onnx",
  "assets/tts/ort/ort.wasm.min.js",
  "assets/tts/ort/ort-wasm-simd-threaded.mjs",
  "assets/tts/ort/ort-wasm-simd-threaded.wasm",
  "assets/tts/ort/LICENSE.txt",
  "assets/tts/ort/NOTICE.txt",
  "assets/tts/LICENSE",
  "assets/tts/voices/f1.bin",
  "assets/tts/voices/m1.bin",
]);

const contentTypes: Record<string, string> = {
  ".js": "text/javascript; charset=utf-8",
  ".mjs": "text/javascript; charset=utf-8",
  ".json": "application/json",
  ".wasm": "application/wasm",
  ".txt": "text/plain; charset=utf-8",
};

export async function GET(request: Request, context: { params: Promise<{ asset: string[] }> }) {
  const { asset } = await context.params;
  const path = asset.join("/");
  if (!allowedAssets.has(path)) return new Response(null, { status: 404 });

  const root = process.env.LOCAL_SPEECH_WEB_DIR || resolve(process.cwd(), "speech-assets");
  const file = await open(/* turbopackIgnore: true */ resolve(root, path), "r").catch(() => null);
  if (!file) return new Response(null, { status: 404, headers: { "Cache-Control": "no-store" } });

  try {
    const stat = await file.stat();
    const etag = `W/"${stat.size}-${stat.mtimeMs}"`;
    const headers = new Headers({
      "Cache-Control": "public, max-age=86400, no-transform",
      "Content-Type": contentTypes[extname(path)] ?? "application/octet-stream",
      ETag: etag,
    });
    if (request.headers.get("if-none-match") === etag) {
      await file.close();
      return new Response(null, { status: 304, headers });
    }

    headers.set("Content-Length", String(stat.size));
    if (request.method === "HEAD") {
      await file.close();
      return new Response(null, { headers });
    }
    const stream = Readable.toWeb(file.createReadStream({ signal: request.signal }));
    return new Response(stream as ReadableStream<Uint8Array>, { headers });
  } catch (error) {
    await file.close();
    throw error;
  }
}

export const HEAD = GET;

import asyncio
import base64
import json
import shutil
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from app.settings import PROJECT_ROOT

ASSETS = PROJECT_ROOT / "frontend/speech-assets/assets"
MAX_SECONDS = 60


class SpeechError(Exception):
    """Audio processing is unavailable."""


async def convert_audio(audio: bytes, *arguments: str, input_format: tuple[str, ...] = ()) -> bytes:
    process = await asyncio.create_subprocess_exec(
        "ffmpeg", "-nostdin", "-hide_banner", "-loglevel", "error", *input_format, "-i", "pipe:0",
        *arguments, "pipe:1", stdin=asyncio.subprocess.PIPE, stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
    )
    try:
        async with asyncio.timeout(40):
            output, _ = await process.communicate(audio)
    except BaseException:
        if process.returncode is None:
            process.kill()
            await process.communicate()
        raise
    if process.returncode or not output:
        raise SpeechError("Audio formatini o‘qib bo‘lmadi.")
    return output


class LocalSpeech:
    def __init__(self) -> None:
        self._recognizer: asyncio.subprocess.Process | None = None
        self._recognizer_lock = asyncio.Lock()
        self._tts_executor = ThreadPoolExecutor(max_workers=1, thread_name_prefix="gapiring")
        self._tts = None

    async def start(self) -> None:
        if not shutil.which("node") or not shutil.which("ffmpeg"):
            raise SpeechError("Node.js va FFmpeg PATH orqali mavjud bo‘lishi kerak.")
        await self._start_recognizer()

    async def _start_recognizer(self) -> None:
        process = await asyncio.create_subprocess_exec(
            "node", str(Path(__file__).with_name("recognizer.cjs")), str(ASSETS / "stt"),
            stdin=asyncio.subprocess.PIPE, stdout=asyncio.subprocess.PIPE,
            limit=2 * 1024 * 1024,
        )
        self._recognizer = process
        try:
            async with asyncio.timeout(60):
                ready = await process.stdout.readline()
            if not json.loads(ready).get("ready"):
                raise SpeechError("STT modelini yuklab bo‘lmadi.")
        except BaseException:
            await self._stop_recognizer()
            raise

    async def _stop_recognizer(self) -> None:
        process, self._recognizer = self._recognizer, None
        if process is not None and process.returncode is None:
            process.kill()
            await process.wait()

    async def close(self) -> None:
        await self._stop_recognizer()
        await asyncio.to_thread(self._tts_executor.shutdown, wait=True, cancel_futures=True)

    async def transcribe(self, audio: bytes) -> str:
        pcm = await convert_audio(
            audio, "-t", str(MAX_SECONDS), "-ac", "1", "-ar", "16000", "-f", "f32le",
        )
        async with self._recognizer_lock:
            if self._recognizer is None or self._recognizer.returncode is not None:
                await self._start_recognizer()
            process = self._recognizer
            try:
                payload = json.dumps({"audio": base64.b64encode(pcm).decode("ascii")})
                process.stdin.write(payload.encode("ascii") + b"\n")
                async with asyncio.timeout(90):
                    await process.stdin.drain()
                    result = json.loads(await process.stdout.readline())
                if "error" in result:
                    raise SpeechError("Ovozni tanib bo‘lmadi.")
                return result["text"]
            except BaseException:
                await self._stop_recognizer()
                raise

    def _synthesize(self, text: str) -> bytes:
        import numpy as np
        from gapiring.engine import PocketONNX

        if self._tts is None:
            class BrowserVoicePocketONNX(PocketONNX):
                def voice_state(self, voice):
                    if voice not in self.voices:
                        shape = self.meta["voice_shapes"][voice]
                        embedding = np.fromfile(self.dir / "voices" / f"{voice}.bin", "<f4")
                        _, _, state = self._main(
                            np.zeros((1, 0, self.ldim), np.float32),
                            embedding.reshape(shape),
                            self._init(self.meta["flow_lm_state_manifest"]),
                        )
                        self.voices[voice] = state
                    return self.voices[voice]

            self._tts = BrowserVoicePocketONNX(
                ASSETS / "tts", suffix="_int8", threads=2, normalize="literary"
            )
        chunks = list(self._tts.speak(text, voice="f1", role="assistant", manner="warm"))
        if not chunks:
            raise SpeechError("Ovoz hosil bo‘lmadi.")
        return np.concatenate(chunks).astype("<f4", copy=False).tobytes()

    async def synthesize(self, text: str) -> bytes:
        loop = asyncio.get_running_loop()
        pcm = await loop.run_in_executor(self._tts_executor, self._synthesize, text)
        return await convert_audio(
            pcm, "-f", "ogg", "-c:a", "libopus", "-b:a", "32k",
            input_format=("-f", "f32le", "-ar", "24000", "-ac", "1"),
        )

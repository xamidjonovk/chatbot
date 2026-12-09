import asyncio
import os
from dotenv import load_dotenv
import httpx

load_dotenv()

OPENROUTER_URL = "https://openrouter.ai/api/v1/chat/completions"
MODEL = "deepseek/deepseek-v4.1-flash-1017"


async def ask_deepseek(prompt: str, system_prompt: str = "Siz aniq va qisqa javob beruvchi muhandissiz.") -> str:
    api_key = os.environ["OPENROUTER_TOKEN"]

    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
        "HTTP-Referer": "https://codify.uz",
        "X-Title": "DeepSeek Client",
    }

    payload = {
        "model": MODEL,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": prompt},
        ],
        "temperature": 0.7,
    }

    timeout = httpx.Timeout(connect=10.0, read=60.0, write=10.0, pool=10.0)
    limits = httpx.Limits(max_connections=50, max_keepalive_connections=20)

    async with httpx.AsyncClient(timeout=timeout, limits=limits, http2=True) as client:
        response = await client.post(OPENROUTER_URL, headers=headers, json=payload)
        response.raise_for_status()
        data = response.json()
        return data["choices"][0]["message"]["content"]


async def main() -> None:
    answer = await ask_deepseek("Python'da asyncio.TaskGroup nimasi bilan foydali?")
    print(answer)


if __name__ == "__main__":
    asyncio.run(main())
import argparse
import asyncio
from pathlib import Path
from typing import Literal

from openai import OpenAI
from pydantic import BaseModel

from app.adapters.openrouter import OPENROUTER_BASE, openrouter_client, structured_client
from app.adapters.parameters import load_parameters
from app.settings import Settings


class Topic(BaseModel):
    mavzu: str
    daraja: Literal["boshlang‘ich", "o‘rta", "yuqori"]


async def run_async(settings: Settings, profile: Path, mode: str, question: str) -> None:
    options = load_parameters(profile).request_options()
    messages = [{"role": "user", "content": question}]
    assert settings.openrouter_token is not None
    async with openrouter_client(settings.openrouter_token.get_secret_value()) as sdk:
        if mode == "stream":
            stream = await sdk.chat.completions.create(
                model=settings.openrouter_model, messages=messages, stream=True, **options
            )
            async with stream:
                async for chunk in stream:
                    if chunk.choices:
                        print(chunk.choices[0].delta.content or "", end="", flush=True)
            print()
        else:
            client = structured_client(sdk)
            result = await client.chat.completions.create(
                model=settings.openrouter_model,
                messages=messages,
                response_model=Topic,
                max_retries=1,
                **options,
            )
            print(result.model_dump_json(indent=2))


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("question")
    parser.add_argument("--profile", type=Path, default=Path("profiles/catalog.json"))
    parser.add_argument("--mode", choices=["text", "stream", "instructor"], default="text")
    args = parser.parse_args()
    settings = Settings(llm_mode="openrouter")
    if args.mode != "text":
        asyncio.run(run_async(settings, args.profile, args.mode, args.question))
        return

    assert settings.openrouter_token is not None
    with OpenAI(
        api_key=settings.openrouter_token.get_secret_value(),
        base_url=OPENROUTER_BASE,
        timeout=20.0,
        max_retries=0,
    ) as sdk:
        response = sdk.chat.completions.create(
            model=settings.openrouter_model,
            messages=[{"role": "user", "content": args.question}],
            **load_parameters(args.profile).request_options(),
        )
    if not response.choices:
        raise SystemExit("Model tanlov qaytarmadi.")
    choice = response.choices[0]
    print(choice.message.content or "(matn qaytmadi)")
    print("model:", response.model, "finish_reason:", choice.finish_reason)
    if response.usage:
        print("usage:", response.usage.model_dump_json())


if __name__ == "__main__":
    main()

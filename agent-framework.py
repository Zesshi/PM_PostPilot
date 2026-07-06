import argparse
import asyncio
import os
from pathlib import Path

from agent_framework import Agent
from agent_framework.exceptions import ChatClientException
from agent_framework.foundry import FoundryChatClient
from azure.identity import AzureCliCredential
from dotenv import load_dotenv


PROMPT_PATH = Path("assets/prompts/study-orchestrator.system.md")
AZURE_CLI_TIMEOUT_SECONDS = 60


def load_required_env(name: str) -> str:
    value = os.getenv(name)
    if not value:
        raise ValueError(
            f"Missing environment variable '{name}'. Add it to your .env file first."
        )
    return value


def load_instructions(path: Path) -> str:
    if not path.exists():
        raise FileNotFoundError(f"Prompt file not found: {path}")
    return path.read_text(encoding="utf-8").strip()


def build_agent() -> Agent:
    client = FoundryChatClient(
        project_endpoint=load_required_env("PROJECT_ENDPOINT"),
        model=load_required_env("MODEL_DEPLOYMENT_NAME"),
        credential=AzureCliCredential(process_timeout=AZURE_CLI_TIMEOUT_SECONDS),
    )

    return Agent(
        client=client,
        name="PostPilot",
        instructions=load_instructions(PROMPT_PATH),
        tools=[],
    )


async def run_once(user_prompt: str) -> None:
    agent = build_agent()
    try:
        response = await agent.run(user_prompt)
    except ChatClientException as exc:
        raise RuntimeError(
            "Foundry request failed. Check az login, PROJECT_ENDPOINT, "
            "MODEL_DEPLOYMENT_NAME, and your access to the Foundry project."
        ) from exc
    print("\n=== Agent Response ===\n")
    print((response.text or "").strip())


async def run_interactive() -> None:
    agent = build_agent()
    session = agent.create_session()

    print("Interactive mode started. Type 'exit' or 'quit' to stop.\n")

    while True:
        user_prompt = input("You> ").strip()
        if not user_prompt:
            continue
        if user_prompt.lower() in {"exit", "quit"}:
            print("Session ended.")
            return

        try:
            response = await agent.run(user_prompt, session=session)
        except ChatClientException as exc:
            raise RuntimeError(
                "Foundry request failed. Check az login, PROJECT_ENDPOINT, "
                "MODEL_DEPLOYMENT_NAME, and your access to the Foundry project."
            ) from exc

        print("\nAgent>\n")
        print((response.text or "").strip())
        print()


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Run the PostPilot test agent against Microsoft Foundry."
    )
    parser.add_argument(
        "--interactive",
        action="store_true",
        help="Start an interactive chat session with the agent.",
    )
    parser.add_argument(
        "prompt",
        nargs="?",
        default="Erklaere mir kurz und einfach, was ein Router ist.",
        help="Prompt sent to the agent.",
    )
    return parser.parse_args()


def main() -> None:
    load_dotenv()
    args = parse_args()
    if args.interactive:
        asyncio.run(run_interactive())
    else:
        asyncio.run(run_once(args.prompt))


if __name__ == "__main__":
    main()

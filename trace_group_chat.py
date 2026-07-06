import asyncio
import os
import sys
from pathlib import Path

from agent_framework import AgentResponseUpdate, Message
from agent_framework.foundry import FoundryChatClient
from azure.identity import DefaultAzureCredential
from dotenv import load_dotenv

from orchestration import build_postpilot_group_chat


def _text_from_event_data(data) -> str:
    if isinstance(data, AgentResponseUpdate):
        return data.text
    if isinstance(data, Message):
        return data.text
    if isinstance(data, list):
        return "\n".join(getattr(item, "text", str(item)) for item in data)
    return str(data)


def _author_from_event_data(data) -> str:
    if isinstance(data, (AgentResponseUpdate, Message)):
        return data.author_name or "unknown"
    return "workflow"


async def main() -> None:
    load_dotenv(dotenv_path=Path(__file__).with_name(".env"))

    task = " ".join(sys.argv[1:]).strip()
    if not task:
        task = "Erklaere mir kurz, was ein Router ist. Nutze die Theoriequellen, falls vorhanden."

    client = FoundryChatClient(
        project_endpoint=os.environ["FOUNDRY_PROJECT_ENDPOINT"],
        model=os.environ["AZURE_AI_MODEL_DEPLOYMENT_NAME"],
        credential=DefaultAzureCredential(),
    )
    workflow = build_postpilot_group_chat(client)

    print(f"Task: {task}\n")
    last_author = None
    async for event in workflow.run(task, stream=True):
        if event.type not in ("intermediate", "output"):
            continue

        author = _author_from_event_data(event.data)
        text = _text_from_event_data(event.data)
        if not text:
            continue

        if author != last_author:
            if last_author is not None:
                print()
            print(f"[{event.type}] {author}:")
            last_author = author

        print(text, end="" if isinstance(event.data, AgentResponseUpdate) else "\n")

    print()


if __name__ == "__main__":
    asyncio.run(main())

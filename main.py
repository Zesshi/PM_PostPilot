# Copyright (c) Microsoft. All rights reserved.

import os
from contextlib import AsyncExitStack
from pathlib import Path

from agent_framework import Agent, Content, InMemoryHistoryProvider
from agent_framework.openai import OpenAIChatCompletionClient
from agent_framework_foundry_hosting import ResponsesHostServer
from azure.ai.projects.aio import AIProjectClient
from azure.identity.aio import DefaultAzureCredential
from dotenv import load_dotenv

from course_context import CourseMaterialContext

# Load environment variables from .env file
load_dotenv(dotenv_path=Path(__file__).with_name(".env"))

PROMPT_DIR = Path(__file__).parent / "assets" / "prompts"
SKILL_DIR = Path(__file__).parent / "assets" / "skills"


def required_env(*names: str) -> str:
    for name in names:
        value = os.environ.get(name, "").strip()
        if value and not value.startswith(("${", "<")):
            return value
    joined_names = ", ".join(names)
    raise RuntimeError(f"Missing required environment variable. Expected one of: {joined_names}")


def load_prompt(file_name: str) -> str:
    return (PROMPT_DIR / file_name).read_text(encoding="utf-8").strip()


def load_skill(skill_name: str) -> str:
    return (SKILL_DIR / skill_name / "SKILL.md").read_text(encoding="utf-8").strip()


def build_instructions() -> str:
    return (
        load_prompt("postpilot.system.md")
        + "\n\n"
        + load_skill("ict-campus-materials")
        + "\n\n"
        + load_skill("exam-preparation")
        + "\n\n"
        + load_skill("usage-boundaries")
    )


class ProjectChatClient(OpenAIChatCompletionClient):
    def __init__(self, project_endpoint: str, model: str):
        self.credential = DefaultAzureCredential()
        self.project = AIProjectClient(endpoint=project_endpoint, credential=self.credential)
        super().__init__(model=model, async_client=self.project.get_openai_client())

    async def __aenter__(self):
        return self

    async def __aexit__(self, *exc_info):
        async with AsyncExitStack() as stack:
            stack.push_async_callback(self.credential.close)
            stack.push_async_callback(self.project.close)
            stack.push_async_callback(self.client.close)

    def _prepare_content_for_openai(self, content: Content) -> dict:
        # Responses-host file inputs can arrive as IDs rather than inline file data.
        if content.type == "hosted_file" and content.file_id:
            return {"type": "file", "file": {"file_id": content.file_id}}
        return super()._prepare_content_for_openai(content)


def create_agent(*, hosted: bool = False) -> Agent:
    project_endpoint = required_env("FOUNDRY_PROJECT_ENDPOINT", "PROJECT_ENDPOINT")
    model = required_env("AZURE_AI_MODEL_DEPLOYMENT_NAME", "MODEL_DEPLOYMENT_NAME")
    # Copilot speaks Responses to the host; Astra is invoked via the project's Chat Completions API.
    client = ProjectChatClient(project_endpoint, model)

    return Agent(
        client=client,
        name="postpilot",
        description="Single-agent learning helper with optional ICT-Campus material search.",
        instructions=build_instructions(),
        # ResponsesHostServer supplies history itself and rejects a second history provider.
        context_providers=[CourseMaterialContext()] if hosted else [InMemoryHistoryProvider(), CourseMaterialContext()],
        default_options={"store": False},
    )


def ignore_caller_options(request, options: dict) -> dict:
    # Copilot/Foundry forward Responses fields (model, metadata, include, text, truncation, ...).
    # The host would pass them to Chat Completions, which rejects them; the agent owns its model settings.
    return {}


def main():
    server = ResponsesHostServer(create_agent(hosted=True), prepare_options=ignore_caller_options)
    server.run()


if __name__ == "__main__":
    main()

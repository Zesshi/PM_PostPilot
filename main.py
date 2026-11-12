# Copyright (c) Microsoft. All rights reserved.

import os
from pathlib import Path

from agent_framework import Agent
from agent_framework.foundry import FoundryChatClient
from agent_framework_foundry_hosting import ResponsesHostServer
from azure.identity import DefaultAzureCredential
from dotenv import load_dotenv

from document_retrieval import make_ict_campus_material_search_tool
from model_routing import ModelRoutingMiddleware, RoutingTurnMiddleware, SolComplexityClassifier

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


def create_agent() -> Agent:
    project_endpoint = required_env("FOUNDRY_PROJECT_ENDPOINT", "PROJECT_ENDPOINT")
    sol_model = required_env("AZURE_AI_MODEL_DEPLOYMENT_NAME", "MODEL_DEPLOYMENT_NAME")
    astra_model = required_env("POSTPILOT_ASTRA_MODEL_DEPLOYMENT_NAME")
    if sol_model == astra_model:
        raise RuntimeError("Sol and Astra must use different model deployment names.")
    credential = DefaultAzureCredential()

    client = FoundryChatClient(
        project_endpoint=project_endpoint,
        model=sol_model,
        credential=credential,
    )

    return Agent(
        client=client,
        name="postpilot",
        description="Single-agent learning helper with optional ICT-Campus material search.",
        instructions=build_instructions(),
        tools=[make_ict_campus_material_search_tool()],
        middleware=[
            RoutingTurnMiddleware(),
            ModelRoutingMiddleware(
                sol_model,
                astra_model,
                SolComplexityClassifier(project_endpoint, sol_model, credential),
            ),
        ],
        default_options={
            "store": False,
            "verbosity": "low",
        },
    )


def main():
    server = ResponsesHostServer(create_agent())
    server.run()


if __name__ == "__main__":
    main()

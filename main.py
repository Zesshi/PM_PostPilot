# Copyright (c) Microsoft. All rights reserved.

import os
from pathlib import Path

from agent_framework import WorkflowAgent
from agent_framework.foundry import FoundryChatClient
from agent_framework_foundry_hosting import ResponsesHostServer
from azure.identity import DefaultAzureCredential
from dotenv import load_dotenv

from orchestration import build_postpilot_group_chat

# Load environment variables from .env file
load_dotenv(dotenv_path=Path(__file__).with_name(".env"))


def required_env(*names: str) -> str:
    for name in names:
        value = os.environ.get(name)
        if value and not value.startswith("${"):
            return value
    joined_names = ", ".join(names)
    raise RuntimeError(f"Missing required environment variable. Expected one of: {joined_names}")


def main():
    project_endpoint = required_env("FOUNDRY_PROJECT_ENDPOINT", "PROJECT_ENDPOINT")
    credential = DefaultAzureCredential()

    client = FoundryChatClient(
        project_endpoint=project_endpoint,
        model=required_env("AZURE_AI_MODEL_DEPLOYMENT_NAME", "MODEL_DEPLOYMENT_NAME"),
        credential=credential,
    )

    orchestrator_client = FoundryChatClient(
        project_endpoint=project_endpoint,
        model=required_env("POSTPILOT_ORCHESTRATOR_MODEL_DEPLOYMENT_NAME"),
        credential=credential,
    )

    workflow = build_postpilot_group_chat(client, orchestrator_client=orchestrator_client)

    agent = WorkflowAgent(
        workflow,
        name="postpilot-group-chat",
        description="Hosted wrapper for the PostPilot group chat workflow.",
    )

    server = ResponsesHostServer(agent)
    server.run()


if __name__ == "__main__":
    main()

import asyncio
from dotenv import load_dotenv
from agent_framework.foundry import FoundryChatClient
# local dev - reuses `az login`
from azure.identity import AzureCliCredential
 
# prod - uses managed identity
# from azure.identity import DefaultAzureCredential

from agent_framework import Agent

load_dotenv()
 
client = FoundryChatClient(
    project_endpoint=os.getenv("PROJECT_ENDPOINT"),
    model=os.getenv("MODEL_DEPLOYMENT_NAME"),
    credential=AzureCliCredential(),
)
 
async def main():
    agent = Agent(
        client=client,
        name="ExpenseClaimAgent",
        instructions="You are an AI assistant for expense claim submission...",
        tools=[submit_claim],
    )

 
if __name__ == "__main__":
    asyncio.run(main())
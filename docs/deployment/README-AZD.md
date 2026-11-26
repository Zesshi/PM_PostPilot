Basic Deployment Info

# Basic Hosted Agent (Responses Protocol)

A minimal [Agent Framework](https://github.com/microsoft/agent-framework) agent hosted on Microsoft Foundry using the **Responses protocol**. This sample demonstrates basic request/response interaction and multi-turn conversations.

## How it works

`ResponsesHostServer` exposes the Responses protocol to Copilot. Internally,
`OpenAIChatCompletionClient` calls the configured Astra deployment using Chat
Completions via the authenticated Foundry project client. These are separate
protocol boundaries; do not change the hosted protocol to Chat Completions.
The host's `prepare_options=ignore_caller_options` hook drops caller-supplied
Responses fields (`model`, `metadata`, `include`, `text`, `truncation`, `reasoning`, …)
that Copilot sends. Without it the host forwards them to Chat Completions and every
Copilot turn fails with `server_error: An internal server error occurred.`
See [main.py](../../main.py).

**Dependencies:** zip deploys use a remote build that installs `requirements.txt`
at deploy time. Keep exact version pins so a redeploy cannot silently pull a newer
hosting/framework release; upgrade deliberately, rerun the tests, then deploy.

**Release check:** deploy the updated agent package (including its requirements,
`course_context.py` and `assets/`) with access to the configured model and search
index. Verify the Copilot publication points to the new active **CampusGPT**
version, not the earlier **prod-postpilot** agent. In a fresh published chat try
`What is DNS?`, then a module 187 practice question requiring a real indexed
source. If either fails, correlate the UTC time and response ID with that version's
Foundry session logs. A local model call does not check the channel or hosted identity.

## Option 1: Azure Developer CLI (`azd`)

<details>
<summary><strong>Show steps</strong></summary>

### Prerequisites

1. **Azure Developer CLI (`azd`)** — [Install azd](https://learn.microsoft.com/en-us/azure/developer/azure-developer-cli/install-azd)
2. Install the AI agent extension:
   ```bash
   azd ext install microsoft.foundry
   ```
3. Authenticate:
   ```bash
   azd auth login
   ```

### Initialize the agent project

No cloning required. Create a new folder and initialize from the manifest:

```bash
mkdir my-basic-agent && cd my-basic-agent

azd ai agent init -m https://github.com/microsoft-foundry/foundry-samples/blob/main/samples/python/hosted-agents/agent-framework/responses/01-basic/agent.manifest.yaml
```

Follow the prompts to configure your Foundry project and model deployment. If you don't have an existing Foundry project, `azd ai agent init` will guide you through creating one.

### Provision Azure resources (if needed)

If you don't already have a Foundry project and model deployment:

```bash
azd provision
```

### Run the agent locally

```bash
azd ai agent run
```

The agent host will start on `http://localhost:8088`.

### Invoke the local agent

In a separate terminal, from the project directory:

```bash
azd ai agent invoke --local "Hi"
```

### Deploy to Foundry

Once tested locally, deploy to Microsoft Foundry:

```bash
azd deploy
```

For the full deployment guide, see [Deploy a hosted agent](https://learn.microsoft.com/en-us/azure/foundry/agents/how-to/deploy-hosted-agent).

### Invoke the deployed agent

```bash
azd ai agent invoke "Hi"
```

</details>

## Option 2: VS Code (Foundry Toolkit)

### Prerequisites

1. **VS Code** with the **[Foundry Toolkit](https://marketplace.visualstudio.com/items?itemName=ms-azuretools.azure-ai-foundry)** extension installed.
2. Sign in to Azure in VS Code.

### Create the project

1. Open the Command Palette (`Ctrl+Shift+P`) and run **Foundry Toolkit: Create Hosted Agent**.
2. Select this sample from the gallery. The extension scaffolds the project into a new workspace and generates `agent.yaml`, `.env`, and `.vscode/tasks.json` + `launch.json` automatically.
3. Complete the **Foundry Project Setup** to pick the subscription and Foundry project (or create a new one).

### Run and debug the agent

Press **F5** to start the agent in debug mode. The agent host will start on `http://localhost:8088`.

### Test with Agent Inspector

1. Open the Command Palette (`Ctrl+Shift+P`) and run **Foundry Toolkit: Open Agent Inspector**.
2. The Inspector connects to the running agent. Send messages to chat and view streamed responses.

### Deploy to Foundry

1. Open the Command Palette (`Ctrl+Shift+P`) and run **Foundry Toolkit: Deploy Hosted Agent**. The extension opens a **Deploy Hosted Agent** wizard and reads `agent.yaml` to auto-populate settings.
2. If prompted, complete **Foundry Project Setup** to select subscription and project.
3. On the **Basics** tab, choose deployment method (**Code** or **Container**) and confirm the agent name.
4. On **Review + Deploy**, confirm runtime details, pick **CPU and Memory** size, and click **Deploy**.
5. After deployment, invoke the agent in the Agent Playground and stream live logs from the **Logs** tab.

## Next steps

- [Quickstart: Create a hosted agent](https://learn.microsoft.com/en-us/azure/foundry/agents/quickstarts/quickstart-hosted-agent) — end-to-end walkthrough using `azd`
- [Tool catalog](https://learn.microsoft.com/en-us/azure/foundry/agents/concepts/tool-catalog) — browse available tools to extend your agent (Bing Search, Azure AI Search, file search, code interpreter, and more)
- [Manage hosted agents](https://learn.microsoft.com/en-us/azure/foundry/agents/how-to/manage-hosted-agent) — monitor and manage deployed agents
- [Add tools to your agent](https://github.com/microsoft-foundry/foundry-samples/tree/c14a01b61eb6a59aeae140f7db07b420f85fcfb4/samples/python/hosted-agents/agent-framework/responses/02-tools/) — sample with local tool functions
- [Connect to MCP servers](https://github.com/microsoft-foundry/foundry-samples/tree/c14a01b61eb6a59aeae140f7db07b420f85fcfb4/samples/python/hosted-agents/agent-framework/responses/03-mcp/) — sample using remote MCP tool providers
- [Use Foundry Toolbox](https://github.com/microsoft-foundry/foundry-samples/tree/c14a01b61eb6a59aeae140f7db07b420f85fcfb4/samples/python/hosted-agents/agent-framework/responses/04-foundry-toolbox/) — sample with Azure Foundry Toolbox integration

from pathlib import Path

from agent_framework import Agent
from agent_framework.foundry import FoundryChatClient
from agent_framework.orchestrations import GroupChatBuilder

from document_retrieval import RETRIEVAL_PROFILES, make_learning_material_search_tool


PROMPT_DIR = Path(__file__).parent / "assets" / "prompts"
SKILL_DIR = Path(__file__).parent / "assets" / "skills"


EXPERT_SPECS = [
    {
        "name": "study-expert-theory",
        "description": "Liefert Theorie-Erklaerungen aus den offiziellen PPTX-Unterlagen.",
        "prompt_file": "study-expert-theory.system.md",
        "retrieval_profile": "theory",
    },
    {
        "name": "study-expert-assignments",
        "description": "Liefert Aufgabenstellungen, Meilensteine und Kriterien aus DOCX-Auftraegen.",
        "prompt_file": "study-expert-assignments.system.md",
        "retrieval_profile": "assignments",
    },
    {
        "name": "study-expert-knowledge",
        "description": "Liefert technische Vertiefung aus Fach- und Referenzunterlagen.",
        "prompt_file": "study-expert-knowledge.system.md",
    },
    {
        "name": "study-expert-coach",
        "description": "Liefert didaktische Strategie und Coaching-Hinweise ohne eigenes Fachwissen.",
        "prompt_file": "study-expert-coach.system.md",
    },
]


def load_prompt(file_name: str) -> str:
    return (PROMPT_DIR / file_name).read_text(encoding="utf-8").strip()


def load_skill(skill_name: str) -> str:
    return (SKILL_DIR / skill_name / "SKILL.md").read_text(encoding="utf-8").strip()


def build_expert_instructions(spec: dict[str, str]) -> str:
    instructions = load_prompt(spec["prompt_file"])
    retrieval_profile_name = spec.get("retrieval_profile")

    if not retrieval_profile_name:
        return instructions

    profile = RETRIEVAL_PROFILES[retrieval_profile_name]
    return (
        instructions
        + "\n\n"
        + load_skill("source-grounded-document-expert")
        + "\n\n"
        + "## DOCUMENT RETRIEVAL CONFIG\n"
        + f"- Verwende fuer deine Quellenrecherche das Tool `{profile.tool_name}`.\n"
        + "- Dieser Experte darf nur die vom Tool zurueckgegebenen Dateitypen verwenden.\n"
        + "- Rufe das Tool auf, bevor du fachliche Inhalte beantwortest.\n"
    )


def build_expert(client: FoundryChatClient, spec: dict[str, str]) -> Agent:
    retrieval_profile_name = spec.get("retrieval_profile")
    tools = None

    if retrieval_profile_name:
        profile = RETRIEVAL_PROFILES[retrieval_profile_name]
        tools = [make_learning_material_search_tool(profile)]

    return Agent(
        client=client,
        name=spec["name"],
        description=spec["description"],
        instructions=build_expert_instructions(spec),
        tools=tools,
        default_options={"store": False},
    )


def build_postpilot_group_chat(client: FoundryChatClient, orchestrator_client: FoundryChatClient | None = None):
    experts = [build_expert(client, spec) for spec in EXPERT_SPECS]
    orchestrator_client = orchestrator_client or client

    orchestrator = Agent(
        client=orchestrator_client,
        name="study-orchestrator",
        description="Koordiniert die Lernantwort und entscheidet, welche Experten sprechen sollen.",
        instructions=(
            load_prompt("study-orchestrator.system.md")
            + "\n\n"
            + "## GROUP CHAT ORCHESTRATION MODE\n"
            + "Du bist in diesem Prototyp der Group-Chat-Orchestrator. "
            + "Dir stehen diese Teilnehmer zur Verfuegung: "
            + ", ".join(spec["name"] for spec in EXPERT_SPECS)
            + ".\n"
            + "- Waehle die passenden Experten gemaess deiner Routing Guidance aus.\n"
            + "- Nutze `study-expert-theory` fuer Begriffe, Konzepte und Theoriefragen.\n"
            + "- Nutze `study-expert-assignments` fuer Aufgabenstellung, Meilensteine, Kriterien und Rahmenbedingungen.\n"
            + "- Nutze `study-expert-knowledge` fuer technische Vertiefung, CLI-, Code- oder Implementierungsdetails.\n"
            + "- Nutze `study-expert-coach` fuer Frustration, Lernstrategie, Hilfe zur Selbsthilfe und didaktische Verpackung.\n"
            + "- Bei komplexen Lernblockaden kombiniere mehrere Experten statt nur einen auszuwaehlen.\n"
            + "- Fasse danach fuer den Nutzer knapp und lernfoerdernd zusammen.\n"
            + "- Wenn Experten `INFO_NOT_FOUND` oder fehlende Quellen melden, erfinde keine Fachinhalte, sondern sage transparent, welche Quelle fehlt.\n"
        ),
        default_options={
            "store": False,
            "reasoning": {"effort": "none"},
            "verbosity": "low",
        },
    )

    return GroupChatBuilder(
        participants=experts,
        orchestrator_agent=orchestrator,
        termination_condition=lambda messages: sum(1 for msg in messages if msg.role == "assistant") >= 8,
        max_rounds=4,
    ).build()

from pathlib import Path

from agent_framework import Agent
from agent_framework.foundry import FoundryChatClient
from agent_framework.orchestrations import GroupChatBuilder


PROMPT_DIR = Path(__file__).parent / "assets" / "prompts"


EXPERT_SPECS = [
    {
        "name": "study-expert-theory",
        "description": "Liefert Theorie-Erklaerungen aus den offiziellen PPTX-Unterlagen.",
        "prompt_file": "study-expert-theory.system.md",
    },
    {
        "name": "study-expert-assignments",
        "description": "Liefert Aufgabenstellungen, Meilensteine und Kriterien aus DOCX-Auftraegen.",
        "prompt_file": "study-expert-assignments.system.md",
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


def build_expert(client: FoundryChatClient, spec: dict[str, str]) -> Agent:
    return Agent(
        client=client,
        name=spec["name"],
        description=spec["description"],
        instructions=load_prompt(spec["prompt_file"]),
        default_options={"store": False},
    )


def build_postpilot_group_chat(client: FoundryChatClient):
    experts = [build_expert(client, spec) for spec in EXPERT_SPECS]

    orchestrator = Agent(
        client=client,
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
        default_options={"store": False},
    )

    return GroupChatBuilder(
        participants=experts,
        orchestrator_agent=orchestrator,
        termination_condition=lambda messages: sum(1 for msg in messages if msg.role == "assistant") >= 8,
        intermediate_output_from=experts,
        max_rounds=8,
    ).build()

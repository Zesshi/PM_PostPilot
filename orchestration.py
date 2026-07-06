from pathlib import Path

from agent_framework import Agent
from agent_framework.foundry import FoundryChatClient
from agent_framework.orchestrations import GroupChatBuilder


PROMPT_DIR = Path(__file__).parent / "assets" / "prompts"


def load_prompt(file_name: str) -> str:
    return (PROMPT_DIR / file_name).read_text(encoding="utf-8").strip()


def build_postpilot_group_chat(client: FoundryChatClient):
    theory_expert = Agent(
        client=client,
        name="study-expert-theory",
        description="Liefert Theorie-Erklaerungen aus den offiziellen PPTX-Unterlagen.",
        instructions=load_prompt("study-expert-theory.system.md"),
        default_options={"store": False},
    )

    orchestrator = Agent(
        client=client,
        name="study-orchestrator",
        description="Koordiniert die Lernantwort und entscheidet, wann der Theory Expert sprechen soll.",
        instructions=(
            load_prompt("study-orchestrator.system.md")
            + "\n\n"
            + "## GROUP CHAT ORCHESTRATION MODE\n"
            + "Du bist in diesem Prototyp der Group-Chat-Orchestrator. "
            + "Dir steht aktuell genau ein Teilnehmer zur Verfuegung: `study-expert-theory`.\n"
            + "- Waehle zuerst `study-expert-theory`, wenn die Nutzerfrage fachliche Theorie betrifft.\n"
            + "- Beende erst, nachdem `study-expert-theory` sichtbar beigetragen hat oder klar ist, dass keine Theoriequelle vorliegt.\n"
            + "- Fasse danach fuer den Nutzer knapp und lernfoerdernd zusammen.\n"
            + "- Wenn der Expert `INFO_NOT_FOUND` meldet, erfinde keine Fachinhalte, sondern sage transparent, dass die Quelle fehlt.\n"
        ),
        default_options={"store": False},
    )

    return GroupChatBuilder(
        participants=[theory_expert],
        orchestrator_agent=orchestrator,
        termination_condition=lambda messages: sum(1 for msg in messages if msg.role == "assistant") >= 4,
        intermediate_output_from=[theory_expert],
        max_rounds=4,
    ).build()

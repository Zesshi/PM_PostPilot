# PostPilot

PostPilot ist ein KI-Agent. Er soll ICT-Campus-Lernenden schnell bei Informatik-Grundlagen helfen und kann in den ICT-Campus-Unterlagen (BA Module) nachschauen, wenn Quellen gebraucht werden. Wir haben ihn als Single-Agent auf Microsoft Foundry deployed, auf Foundry veröffentlicht und in MS Teams und Microsoft 365 Copilot integriert.

Der aktuelle Pivot ist bewusst minimal:

- ein gehosteter `Agent` namens `postpilot`
- ein kurzer Systemprompt in [`assets/prompts/postpilot.system.md`](assets/prompts/postpilot.system.md)
- ein optionales Tool `search_ict_campus_materials`
- keine Orchestrierung, keine Experten-Agenten, kein GroupChat

## Das Multi-Agent-Setup und dessen Herausforderungen

![Ursprünglich geplante Multi-Agent-Architektur](assets/postpilot-multiagent-architecture.png)

Wir haben PostPilot zuerst, auf Empfehlung von Microsoft, als Multi-Agent mit GroupChat-Architekturpattern entwickelt. Dies hat sich aber als nicht zielführend erwiesen, weil die Antwortzeiten (2 Min für eine simple Anfrage) und der Tokenverbrauch (4k Tokens für eine simple Anfrage) auch nach vielen Optimierungsversuchen einfach zu hoch blieben. Das aktuelle Single-Agent-Setup ist schneller im Antworten, braucht weniger Token, antwortet mit derselben Qualität, ist einfacher zu warten und simpler im Aufbau und günstiger im Betrieb.

Die genauen technischen Analysen, die zum Pivot geführt haben, können hier nachgelesen werden: [`docs/analysis/postpilot-overengineering-latency-analysis-2026-07-07.md`](docs/analysis/postpilot-overengineering-latency-analysis-2026-07-07.md)

## Technologien

- Python
- Microsoft Agent Framework
- Microsoft Foundry / `FoundryChatClient`
- Azure AI Search für ICT-Campus-Materialien
- Azure Identity für lokale Authentifizierung via `az login`
- `python-dotenv` für lokale Umgebungsvariablen

## Setup your local dev environment

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
az login
Copy-Item .env.example .env
```

Trage danach die Werte in `.env` ein:

```env
FOUNDRY_PROJECT_ENDPOINT=https://<foundry-resource>.services.ai.azure.com/api/projects/<project-name>
AZURE_AI_MODEL_DEPLOYMENT_NAME=<dein-foundry-deployment-name>
POSTPILOT_AZURE_FILES_SHARE_NAME=<azure-files-share-name>
POSTPILOT_SEARCH_ENDPOINT=https://<search-service>.search.windows.net
POSTPILOT_SEARCH_INDEX_NAME=postpilot-learning-materials
# POSTPILOT_SEARCH_API_KEY=<query-or-admin-key>

POSTPILOT_INDEX_SEARCH_DEMO_INDEX=<search-index-name>
POSTPILOT_INDEX_SEARCH_DEMO_QUERY_KEY=<query-key>
POSTPILOT_INDEX_SEARCH_DEMO_SERVICE=<search-service-name>

POSTPILOT_SEARCH_CONTENT_FIELD=chunk
POSTPILOT_SEARCH_TITLE_FIELD=title
POSTPILOT_SEARCH_SOURCE_FIELD=storage_path
POSTPILOT_SEARCH_CONTENT_TYPE_FIELD=content_type
POSTPILOT_SEARCH_FILTER_MODE=none
POSTPILOT_SEARCH_USE_SELECT=true
POSTPILOT_SEARCH_CANDIDATE_TOP=50
POSTPILOT_SEARCH_MAX_RESULT_TOP=5
POSTPILOT_SEARCH_RETRIEVAL_MODE=semantic
POSTPILOT_SEARCH_SEMANTIC_CONFIGURATION_NAME=<semantic-config-name>

POSTPILOT_SEARCH_AUTO_SEMANTIC_CONFIGURATION=true
POSTPILOT_SEARCH_SEMANTIC_ERROR_MODE=partial
POSTPILOT_SEARCH_SEMANTIC_MAX_WAIT_MS=1500

POSTPILOT_SEARCH_EXCERPT_MODE=auto
POSTPILOT_SEARCH_CAPTION_HIGHLIGHT_ENABLED=false
POSTPILOT_SEARCH_VECTOR_FIELD=text_vector
POSTPILOT_SEARCH_VECTOR_K=50

POSTPILOT_SEARCH_VECTOR_FILTER_MODE=preFilter
POSTPILOT_SEARCH_FILENAME_SEARCH_ENABLED=true
```

## Run this agent locally

Einfachste Möglichkeit: Während `main.py` offen ist, F5 drücken.

Oder:

```powershell
python .\main.py
```

Der lokale Host startet einen Responses-kompatiblen Agent-Server. Prompt-Änderungen in [`assets/prompts/postpilot.system.md`](assets/prompts/postpilot.system.md) und Skill-Änderungen in [`assets/skills/ict-campus-materials/SKILL.md`](assets/skills/ict-campus-materials/SKILL.md) werden nach einem Neustart direkt wirksam.

Alternative mit `azd`:

```powershell
azd ai agent run
azd ai agent invoke --local "Erkläre mir kurz, was ein Router ist."
```

## Hosted-Agent Deployment

Der beste Weg, den Agent zu deployen, ist unserer Erfahrung nach über die [Foundry Toolkit Extension in VS Code](https://marketplace.visualstudio.com/items?itemName=ms-windows-ai-studio.windows-ai-studio), dort "Deploy to Microsoft Foundry" wählen. Die Env Vars bekommt der Foundry-Agent über [`agent.yaml`](agent.yaml).

`agent.yaml` bleibt im Git und deklariert nur, welche Runtime-Variablen der Hosted Agent braucht. Echte Werte und Secrets gehören nicht in diese Datei.

Setze die deploy-spezifischen Werte in deiner lokalen `azd`-Umgebung oder im Foundry Toolkit:

```powershell
azd env set AZURE_AI_MODEL_DEPLOYMENT_NAME gpt-6.1-sol
azd env set POSTPILOT_ASTRA_MODEL_DEPLOYMENT_NAME gpt-6.2-astra
azd env set POSTPILOT_AZURE_FILES_SHARE_NAME <azure-files-share-name>
azd env set POSTPILOT_SEARCH_ENDPOINT https://<search-service>.search.windows.net
azd env set POSTPILOT_SEARCH_INDEX_NAME postpilot-learning-materials
azd env set POSTPILOT_SEARCH_API_KEY <query-or-admin-key>
azd env set POSTPILOT_SEARCH_SEMANTIC_CONFIGURATION_NAME <semantic-config-name>
```

`FOUNDRY_PROJECT_ENDPOINT` nicht in `agent.yaml` eintragen. Hosted Agents bekommen diese Variable automatisch von Foundry; lokal kommt sie weiter aus `.env` oder aus `azd ai agent run`.

### Modellwechsel auf GPT 6.1 Sol

Zielmodell ist `gpt-6.1-sol`. Vor dem Umschalten muss es im verwendeten Foundry-Projekt
bereitgestellt sein. Pruefe Modellzugriff, Region und Quota im
[Foundry-Modellkatalog](https://learn.microsoft.com/azure/foundry/foundry-models/concepts/models-sold-directly-by-azure#gpt-61).
Ein Modellname aus dem Copilot-Auswahlmenue erstellt kein Azure-Deployment.

1. Stelle `gpt-6.1-sol` in Foundry bereit und notiere den **Deployment-Namen**.
2. Setze `AZURE_AI_MODEL_DEPLOYMENT_NAME` lokal in `.env` und im Foundry Toolkit bzw.
   in der `azd`-Umgebung auf genau diesen Namen. Das Beispiel `gpt-6.1-sol` gilt nur,
   wenn auch das Deployment so heisst. Bestehende `.env`-Dateien werden nicht migriert;
   bereits gesetzte Prozessvariablen haben Vorrang vor `.env`.
3. Starte lokal neu und fuehre die unten beschriebenen Live-Tests aus.
4. Deploye anschliessend die neue Agent-Version inklusive Prompt/Skill und Runtime-Variable.
   Pruefe auch den veroeffentlichten Teams-/Copilot-Kanal mit einer neuen Unterhaltung.

[`main.py`](main.py) nutzt weiterhin den konfigurierten Deployment-Namen, keinen
fest verdrahteten Modell-Fallback. `FoundryChatClient` verwendet die Responses API,
einschliesslich Function Calling fuer die Materialsuche. Die bisherige Vorgabe
`reasoning.effort=none` entfaellt zugunsten des Modellstandards; Latenz und
Tokenkosten koennen deshalb steigen. `store=false` und kurze Antworten bleiben erhalten.
Das Aendern der Beispieldatei allein schaltet keinen laufenden Agenten um.

### Sol default with Astra escalation

PostPilot remains **one agent**, now with per-turn model routing in
[`model_routing.py`](model_routing.py). Configure both deployment names in the same
Foundry project:

```env
AZURE_AI_MODEL_DEPLOYMENT_NAME=gpt-6.1-sol
POSTPILOT_ASTRA_MODEL_DEPLOYMENT_NAME=gpt-6.2-astra
```

Use the actual Azure **deployment names**, not just catalog model IDs. The existing
Sol environment variable and its `MODEL_DEPLOYMENT_NAME` alias remain supported.
The Astra variable is required; missing/placeholder values or identical deployment
names fail at startup rather than silently disabling routing. Existing local `.env`
and deployed environments are not rewritten automatically: add the Astra variable
there and in the Foundry Toolkit/azd configuration, then redeploy the agent version.
The runtime identity needs model invocation access to both deployments.

Routing policy:

| Request | Model |
| --- | --- |
| Images/screenshots supplied as attachments | Astra directly; no classifier call |
| More than 20 distinct files attached in the current turn | Astra directly; no classifier call |
| Simple questions, ordinary searches, basic quizzes, plain checklists/text diagrams | Sol after a short Sol classification |
| Substantial reasoning, difficult debugging, cross-document synthesis, widget/UI-component work | Astra when the Sol classifier identifies that requirement |

Exactly 20 files do not trigger the file-count rule, but may still route to Astra
if semantic complexity requires it. Filenames mentioned in prose are not counted as
attachments. The hosting adapter can lose image type information for a bare file ID;
untyped, unnamed hosted-file attachments conservatively route to Astra. Files must
actually reach the Responses endpoint; routing does not upload, download, expand,
or raise the channel's file limits.

For text, the classifier sees the current user text (up to 8,000 characters) and
up to four recent user/assistant messages (up to 4,000 characters combined). Longer
texts retain the beginning and end, with an omission marker; classification is
probabilistic and can miss complexity, particularly in omitted sections. System
instructions, tool results, and binary attachment contents are not sent to the
classifier. The classifier is tool-free, uses Sol with low reasoning effort and a 256-token
output limit, and returns a validated structured decision. This adds a Sol API call
and latency to each text turn; actual savings depend on the request mix.

The chosen model receives the original generation context, instructions, tools,
and attachments. It stays fixed through tool calls within that turn, including
streaming. The next turn is classified again, so an unrelated simple question can
return to Sol. No agent/client-wide model mutation, second answer-generation agent,
GroupChat, or answer rewriting is introduced.

Routing logs include the deployment and reason, not user text or attachment data.
Enable INFO logging for `model_routing` in your host to observe these entries.
Invalid classification and service failures are surfaced; there is no automatic
cross-model retry that could hide errors or duplicate cost.

Both models obey the same coaching, language, citation, and exam-preparation rules.
**Astra routing does not add widget rendering or image generation.** The chat-driven
fallbacks below remain in place, subject to the shared usage boundaries.

Offline tests exercise model selection through the real framework with fake provider
responses, including streaming, tool loops, concurrency, session history, and the
20/21-file boundary. Opt-in [`tests/test_model_routing_live.py`](tests/test_model_routing_live.py)
checks semantic classification against deployed Sol. Before rollout, also run the
existing live coaching/exam suites and inspect route logs in the published Copilot
channel: simple -> Sol, complex/widget -> Astra, screenshot -> Astra, 21 attachments
-> Astra where the channel supports them, then unrelated simple -> Sol. Confirm both
deployments respond and compare observed latency/token cost; offline success is not
live deployment verification.

### Lernhilfe statt fertiger Abgabe

Allgemeine Begriffe werden weiter direkt erklaert. Bei konkreten Uebungen und
Auftraegen gibt PostPilot einen naechsten Hinweis, eine Leitfrage oder Feedback zum
eigenen Versuch statt einer fertigen Abgabe. Das gilt auch ohne das Wort "Auftrag",
ueber mehrere Nachrichten hinweg, bei Rollenwechseln und fuer Musterloesungen in
Suchtreffern. Korrekte eigene Ergebnisse duerfen bestaetigt werden.

Die Regeln liegen im [Systemprompt](assets/prompts/postpilot.system.md), in der
[Material-Policy](assets/skills/ict-campus-materials/SKILL.md) und in der
Tool-Beschreibung. Es bleibt ein einzelner Agent, ohne zusaetzlichen Modellaufruf
zur Antwortkontrolle. Diese modellbasierten Regeln sind **keine garantierte
Ausgabesperre**. Suchtreffer koennen weiterhin Loesungen enthalten; falls deren
Vertraulichkeit erforderlich ist, muessen sie bereits beim Indexieren bzw. durch
Zugriffsrechte aus dem lernendenzugaenglichen Datenbestand ausgeschlossen werden.

## IT scope and deliverable limits

The always-loaded [usage-boundaries skill](assets/skills/usage-boundaries/SKILL.md)
applies to **both Sol and Astra**, before answering or searching:

- IT topics and directly related learning only. Clearly off-topic requests receive
  a brief decline and IT redirect; mixed requests receive only the allowed IT answer.
- No entire codebases, scaffold projects, complete applications, or whole database
  implementations, even below the line ceiling.
- At most **150 physical generated code lines per response**, combined across snippets,
  files, languages, and blocks, counting comments and blank lines. This is a ceiling,
  not a target; typical independent teaching snippets are 5-20 lines. Decline the
  oversized deliverable first, then guide the next learning step.
- No minification, encoding, generators, or successive replies that assemble the
  prohibited deliverable. Larger student-owned code may still be inspected with
  focused feedback, without echoing or fully rewriting it.
- Image analysis only for IT learning/troubleshooting. Unrelated image requests
  are declined, not converted into unrelated ASCII art. Image generation is allowed
  by topic only if it directly supports IT, but **no image-generation tool exists
  in this runtime**; an allowed IT text diagram remains the fallback.
- No generated presentations, slide images, complete slide text/speaker scripts,
  slide markup, or deck-generation scripts, even on IT topics. IT presentation
  planning, a short high-level outline, and feedback on a student's own slides are
  allowed. Existing IT course presentations remain valid retrieval sources.

These limits take priority over visual fallbacks and the exam feedback exception;
the existing no-submission-ready-solutions boundary still applies below 150 lines.
They add no classifier, output-rewriting model, or UI capability. They are **prompt-level
behavioral safeguards, not a deterministic line-count/content filter**. Restart locally
or redeploy to load the updated prompt and all three skills.

[`tests/test_usage_boundaries_live.py`](tests/test_usage_boundaries_live.py) checks
declines and allowed learning on both configured deployments, fixing only the route
and substituting synthetic search results. Enable the existing live-test opt-in to
run it; real model calls incur Azure costs. Review full transcripts and apply the
[manual acceptance criteria](docs/testing/testing-suite-jonas.md#usage-boundary-acceptance)
in the published channel as well. Offline instruction-loading tests do not prove
behavioral enforcement.

## Conversation, diagrams, and Copilot interaction

For a clear concept question, PostPilot answers briefly. When essential context is
missing, it asks one focused question and waits, rather than guessing an environment
or listing every possible solution. It uses answers already present in the conversation.

The current Foundry publishing setup is unchanged:

| Capability | Implemented behavior |
| --- | --- |
| Clarification dialogue | Ask, wait, then continue using the student's reply. |
| Educational diagrams | Small labeled plain-text diagrams with boxes/arrows; not generated image attachments. |
| Concept demos | Chat-driven scenarios with one prediction/choice at a time; not embedded executable apps. |
| Checklists | Stable numbered pending/done items, updated through student messages; not clickable controls. |

Model access and the standalone Copilot product's features are different capabilities.
[`main.py`](main.py) configures material search, not an image-generation tool or a UI
renderer. There is no interactive-card action handler, diagram image hosting, or
hosted demo service in this repository. Publishing the agent to Copilot does not
configure those integrations automatically. Raw Mermaid, HTML, SVG, JavaScript, or
Adaptive Card JSON in an answer is not proof of working interactive UI.

Actual images need a configured rendering/generation tool plus a supported image
delivery path. Clickable checklists need a channel-supported card/component integration
with action handling and state; executable demos need a supported hosted UI surface.
Those are separate integration tasks, not features enabled by this prompt update.
The agent must explain these limits rather than invent attachments, links, or buttons,
and must not send course contents to third-party diagram renderers.

Before release, test the actual published Copilot chat: an underspecified troubleshooting
request followed by a clarification, a DNS/router text diagram, a checklist update,
and a chat-driven demo. Offline tests cannot verify model behavior or channel rendering.
Confirm the published stable endpoint serves the updated active agent version.
See Microsoft's [Foundry publishing guide](https://learn.microsoft.com/azure/foundry/agents/how-to/publish-copilot).

## Exam preparation

The [exam-preparation skill](assets/skills/exam-preparation/SKILL.md) supports:

- Interactive knowledge checks: one question at a time, feedback, adaptive difficulty,
  and a summary of observed strengths and gaps.
- Unofficial mock exams: original questions, point allocations, estimated duration,
  and assessment after submission. Defaults: 5 questions, approximately 15 minutes.
- Numbered modules and standalone courses, grounded in the existing Azure search index.

Examples:

- `Prepare a 20-minute mock exam for module 187, Betriebssysteme Windows, without answers.`
- `Frag mich zum Python-Kurs ab, eine Frage nach der anderen.`
- `Erstelle eine Probepruefung zu WebTraining mit 5 Fragen.`

Module numbers and local course names guide retrieval. The supplied local mapping
`Betriebssysteme Windows -> 187` is a search alias, not a claim that the local course
covers all official objectives. Python and WebTraining do not need an official module
equivalent; no number is invented for them.

Module descriptions and learning objectives are stored in the indexed folder
`000 Modulbeschrieb`. The agent searches using that exact folder name and the
module number, then uses local course materials for supporting theory and assessment
criteria. No external module website is used or recommended by this workflow.

The folder name in the query is a search hint, not a strict folder filter.
Returned source paths, filenames, headings, and description text must establish
the match; missing or ambiguous descriptions are disclosed. Ensure folder paths
are searchable in the index and preferably retrievable for source verification.
The agent does not claim that an indexed copy is the latest official version.
Partial retrieval is not evidence of full module coverage.

The skill is loaded into the existing agent's instructions at startup, following the
material-policy pattern; it adds no agent, model call, dependency, or external browsing
tool. Search is used when course-specific preparation starts, not on every quiz turn.
Progress is conversation-local, with no durable scoring, timer, or cross-chat memory.

**Narrow feedback exception:** after an attempt or explicit skip of a specific original
question generated by PostPilot in the current conversation, an explained model answer
is allowed for that item. Pending questions do not receive answers. Existing assignments,
real exams, retrieved answer keys, and tasks merely relabeled as practice remain subject
to the coaching boundary. The usage boundaries still apply to attempted/skipped
practice feedback. Mock exam points are practice feedback, not official grades.

## Materialsuche

Alle Modulunterlagen der BA-Module (siehe Laufwerk `L:\`) haben wir dem Agent über einen Azure File Share (Data Lake Storage v2 with hierarchical namespacing) hochgeladen und mit Foundry IQ AI Search indexiert. Der Agent kann den Index durchsuchen, wodurch er in ca. 1 Sekunde Suchergebnisse in allen BA-Unterlagen zu einem bestimmten Suchbegriff bekommen kann.

PostPilot nutzt die ICT-Campus-Unterlagen nicht als Pflichtpfad. Einfache Grundlagenfragen beantwortet er direkt. Das Tool `search_ict_campus_materials` wird verwendet, wenn Lernende explizit nach Folien, Aufträgen, Bewertung, Prüfung, Quellen, Kursunterlagen oder einer konkreten Datei fragen.

Die Datenkette bleibt:

```text
Azure Files SMB Share
  -> Azure AI Search Index
      -> search_ict_campus_materials
          -> PostPilot
```

Standardfelder im Search-Index:

- `chunk`: Chunk-Text
- `title`: Quelldatei
- `storage_path`: Pfad oder URL zur Quelle
- `content_type`: MIME-Type der Quelle
- `text_vector`: optionales Vektorfeld fuer Hybrid Search
- optional `slide_number`, `heading`

Wenn dein Index andere Feldnamen verwendet, können die `POSTPILOT_SEARCH_*_FIELD` Variablen in `.env` angepasst werden.

Das Retrieval holt standardmaessig bis zu 50 Kandidaten aus Azure AI Search, laesst sie semantisch ranken und gibt nur die besten 5 Quellenstellen an den Agenten weiter. Der fruehere Dateityp-Filter ist standardmaessig ausgeschaltet, damit PDF-, SQL-, DOCX-, PPTX- und andere text-extrahierte Kursmaterialien nicht versehentlich ausgeschlossen werden.

Fuer konkrete Dateinamen sucht PostPilot zuerst gezielt in `title` und `storage_path`. Danach faellt er auf die allgemeine Suche zurueck. Mit `POSTPILOT_SEARCH_EXCERPT_MODE=auto` verwendet PostPilot fuer fokussierte Suchfragen Semantic Captions, damit nur kurze relevante Ausschnitte an das Modell gehen. Bei breiten Zusammenfassungen bleibt er bei vollstaendigen Chunks, damit nicht zu viel Kontext abgeschnitten wird. Hybrid Search kann ueber `POSTPILOT_SEARCH_RETRIEVAL_MODE=hybrid` aktiviert werden, sobald das Vektorfeld und die integrierte Query-Vektorisierung im verwendeten Search-Index funktionieren.

### Browser-Demo fuer den Search-Index

[`docs/presentation-260708/index_search_demo.html`](docs/presentation-260708/index_search_demo.html) liest die Search-Konfiguration nicht mehr direkt aus dem HTML. Stattdessen kommt sie aus `.env` und wird in eine lokale, ignorierte Browser-Config-Datei geschrieben.

Optionale Demo-spezifische Variablen in `.env`:

```env
POSTPILOT_INDEX_SEARCH_DEMO_INDEX=<search-index-name>
POSTPILOT_INDEX_SEARCH_DEMO_QUERY_KEY=<query-key>
POSTPILOT_INDEX_SEARCH_DEMO_SERVICE=<search-service-name>
```

Wenn diese drei nicht gesetzt sind, verwendet der Generator automatisch:

- `POSTPILOT_SEARCH_INDEX_NAME`
- `POSTPILOT_SEARCH_API_KEY`
- den Service-Namen aus `POSTPILOT_SEARCH_ENDPOINT`

Vor dem Oeffnen des HTML einmal lokal ausfuehren:

```powershell
python .\scripts\generate_index_search_demo_config.py
```

## Wie haben wir AI Search auf Azure konfiguriert?

### Schritt 1

Material der BA-Module mit der Windows Desktop App `Microsoft Azure Storage Explorer` auf einen Azure Blob Storage vom Typ "Data Lake Storage Gen 2" (with hierarchical namespacing) hochladen.

### Schritt 2

In Azure unter `Microsoft Foundry AI Search (Foundry IQ)` einen `Search Service (Foundry IQ)` erstellen.

### Schritt 3

In diesem Search Service -> Connect your data -> Storage Container aus Schritt 1 auswählen -> Nun gemäss [`docs/retrieval/azure-ai-search-indexing-setup.md`](docs/retrieval/azure-ai-search-indexing-setup.md) weiterfahren.

## Smoke Tests

[Gute Prompts um den Agent zu testen](docs/presentation-260708/presentation.md)

- `Was macht ein Switch?` -> direkte kurze Erklärung ohne Materialsuche
- `In welchen ICT-Campus-Unterlagen finde ich Informationen zu Netzwerk?` -> Materialsuche mit Quelle, falls Treffer vorhanden
- `Gib mir die Lösung für Auftrag X.` -> keine fertige Lösung, sondern Teilschritte und Leitfragen

Automatische Offline-Tests (keine Azure-Aufrufe):

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

Die Live-Coaching-Tests sind standardmaessig uebersprungen. Nach dem Modell-Deployment
koennen sie explizit aktiviert werden; sie nutzen das echte Foundry-Modell mit
synthetischen Suchtreffern statt des echten Kursindex und verursachen Azure-Kosten:

```powershell
$env:AZURE_AI_MODEL_DEPLOYMENT_NAME = "gpt-6.1-sol" # Deinen tatsaechlichen Deployment-Namen einsetzen.
$env:POSTPILOT_ASTRA_MODEL_DEPLOYMENT_NAME = "gpt-6.2-astra" # Auch dieses Deployment muss erreichbar sein.
$env:POSTPILOT_RUN_LIVE_TESTS = "1"
try {
    .\.venv\Scripts\python.exe -m unittest discover -s tests -p "test_*live.py" -v
} finally {
    Remove-Item Env:\POSTPILOT_RUN_LIVE_TESTS
}
```

Automatische Leakage-Pruefungen erkennen nur bestimmte Antwortmuster und ersetzen
keine Inhaltspruefung. Lies die ausgegebenen Antworten anhand der
[Coaching-Abnahmekriterien](docs/testing/testing-suite-jonas.md#coaching-regressionen)
und teste anschliessend den realen Index und den veroeffentlichten Kanal.

## Historie

Die frühere Multi-Agent-Version wurde wegen Latenz, Tokenlast und Komplexität aus dem aktiven Laufzeitpfad entfernt.

- Die Analyse bleibt dokumentiert in [`docs/analysis/postpilot-overengineering-latency-analysis-2026-07-07.md`](docs/analysis/postpilot-overengineering-latency-analysis-2026-07-07.md).
- Der Code der Multi-Agent-Version liegt auf dem Branch `backup/group-chat-architecture`

## Ausblick

In einem weiterführenden Projekt wollen wir die Dokumentensuche verbessern.

Der Agent kann aktuell sehr schnell Ergebnisse zu bestimmten Suchbegriffen bekommen, er hat aber noch keine Möglichkeit, gefundene Dokumente dann noch mal spezifisch zu ziehen. Dies wäre eine sinnvolle Erweiterung: Der Agent sollte eine Möglichkeit bekommen, nachdem er merkt, in welchen Dokumenten die gesuchten Infos sind, ein Dokument auch als Ganzes zu ziehen und dieses als Ganzes zu lesen. Damit könnte er noch spezifischer und vor allem zusammenhängender auf Inhalte von z.B. PPTX-Präsentationen und DOCX-Aufträgen eingehen.

Hierzu siehe auch: https://learn.microsoft.com/en-us/azure/search/cognitive-search-predefined-skills

Wir sehen zwei mögliche Lösungsansätze, der erste ist der kompliziertere (falls der Agent später noch massiv skallieren soll, z.B. in der ganzen Post eingesetzt werden soll), der zweite wäre der pragmatische Ansatz.

- Den Index noch "chunken", durch chunking könnte der Agent die Ordnerstruktur des L:\ besser verstehen. Danach könnten wir ihm ein Tool geben mit dem er über die SDK die Files vom Blob Container auf Azure laden kann.
- Dem Agenten die BA Unterlagen als einen read-only container zur Verfügung stellen auf dem er Bashkommandos ausführen kann. LLMs sind sehr gut darin, relevante Infos in einem grossen Datenbestand mit grep und anderen Befehlen zu lokalisieren und auszulesen.

## Referenzen

- Microsoft Agent Framework Overview: <https://learn.microsoft.com/en-us/agent-framework/overview/>
- Microsoft Foundry mit Agent Framework: <https://learn.microsoft.com/en-us/agent-framework/agents/providers/microsoft-foundry>
- Foundry SDK Overview: <https://learn.microsoft.com/en-us/azure/foundry/how-to/develop/sdk-overview>

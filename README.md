# PostPilot

PostPilot ist ein kleiner Single-Agent-Prototyp auf Microsoft Foundry. Er soll ICT-Campus-Lernenden schnell bei Informatik-Grundlagen helfen und nur dann in den ICT-Campus-Unterlagen nachschauen, wenn Quellen wirklich gebraucht werden.

Der aktuelle Pivot ist bewusst minimal:

- ein gehosteter `Agent` namens `postpilot`
- ein kurzer Systemprompt in `assets/prompts/postpilot.system.md`
- ein optionales Tool `search_ict_campus_materials`
- keine Orchestrierung, keine Experten-Agenten, kein GroupChat

## Warum wir kEIN Multi-Agent Setup mehr haben

Link zu postpilot-multiagent-architecture.png
Bildunterschrift: Ursprünglich geplante Mulit-Agent-Architektur

Wir haben PostPilot zuerst, auf Empfehlung von Microsoft, als Multi-Agent mit GroupChat Architekturpattern entwickelt. Dies hat sich aber als nicht zielführend erwiesen, weil die Antwortzeiten (2 Min für eine simple Anfrage) und der Tokenverbrauch (4k Tokens für eine simple Anfrage) auch nach vielen Optimierungsversuchen einfach zu hoch blieben. Das aktuelle Single-Agent Setup ist schneller im Antworten, braucht weniger Token, antwortet mit derselben Qualität, ist einfacher zu warten und simpler im Aufbau und günstiger im Betrieb.

Die genauen technischen Analysen, die zum Pivot geführt haben, können hier nachgelesen werden: (link zum postpilot-overengineering-latency-analysis-2026-07-07.md)

## Technologien

- Python
- Microsoft Agent Framework
- Microsoft Foundry / `FoundryChatClient`
- Azure AI Search fuer ICT-Campus-Materialien
- Azure Identity fuer lokale Authentifizierung via `az login`
- `python-dotenv` fuer lokale Umgebungsvariablen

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
POSTPILOT_SEARCH_CONTENT_FIELD=chunk
POSTPILOT_SEARCH_TITLE_FIELD=title
POSTPILOT_SEARCH_SOURCE_FIELD=storage_path
POSTPILOT_SEARCH_CONTENT_TYPE_FIELD=content_type
POSTPILOT_SEARCH_FILTER_MODE=searchable_path
POSTPILOT_SEARCH_USE_SELECT=false
```

## Run this agent lovally

Einfachste Möglichkeit: Während `main.py` offen ist F5 drücken.

Oder:

```powershell
python .\main.py
```

Der lokale Host startet einen Responses-kompatiblen Agent-Server. Prompt-Aenderungen in `assets/prompts/postpilot.system.md` und Skill-Aenderungen in `assets/skills/ict-campus-materials/SKILL.md` werden nach einem Neustart direkt wirksam.

Alternative mit `azd`:

```powershell
azd ai agent run
azd ai agent invoke --local "Erklaere mir kurz, was ein Router ist."
```

## Hosted-Agent Deployment

Der beste Weg, den Agent zu deployen, ist unserer Erfahrung nach über die Foundry-Extension in VSCode (verlinken), dort "Deploy to Microsoft Foundry" wählen. Die ENV Vars bekommt der Foundry agent über `agent.yaml`.

`agent.yaml` bleibt im Git und deklariert nur, welche Runtime-Variablen der Hosted Agent braucht. Echte Werte und Secrets gehoeren nicht in diese Datei.

Setze die deploy-spezifischen Werte in deiner lokalen `azd`-Umgebung oder im Foundry Toolkit:

```powershell
azd env set AZURE_AI_MODEL_DEPLOYMENT_NAME gpt-5.1
azd env set POSTPILOT_AZURE_FILES_SHARE_NAME <azure-files-share-name>
azd env set POSTPILOT_SEARCH_ENDPOINT https://<search-service>.search.windows.net
azd env set POSTPILOT_SEARCH_INDEX_NAME postpilot-learning-materials
azd env set POSTPILOT_SEARCH_API_KEY <query-or-admin-key>
```

`FOUNDRY_PROJECT_ENDPOINT` nicht in `agent.yaml` eintragen. Hosted Agents bekommen diese Variable automatisch von Foundry; lokal kommt sie weiter aus `.env` oder aus `azd ai agent run`.

## Materialsuche (RAG)

Alle Modulunterlagen der BA Module (siehe Laufwerk L:\ ) haben wir dem Agent über einen Azure File Share (Data Lake Storage v2 with hierarchical namespacing) hochgeladen und mit Foundry IQ AI Search indexiert. Der Index kann den Index durchsuchen, wodurch er in ca. 1 Sekunde Suchergebnisse in allen BA Unterlagen zu einem bestimmten Suchbegriff bekommen kann.

PostPilot nutzt die ICT-Campus-Unterlagen nicht als Pflichtpfad. Einfache Grundlagenfragen beantwortet er direkt. Das Tool `search_ict_campus_materials` wird verwendet, wenn Lernende explizit nach Folien, Auftraegen, Bewertung, Pruefung, Quellen, Kursunterlagen oder einer konkreten Datei fragen.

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
- optional `slide_number`, `heading`

Wenn dein Index andere Feldnamen verwendet, koennen die `POSTPILOT_SEARCH_*_FIELD` Variablen in `.env` angepasst werden.

Dokumentensuche verbessern: Der Agent kann aktuell sehr schnell Ergebnisse zu bestimmten Suchbegriffen bekommen, er hat aber noch keine Möglichkeit, gefundene Dokumente dann nochmal spezifisch zu ziehen. Dies wäre eine sinnvolle Erweiterung: Der Agent sollte eine Möglichkeit bekommen, nachdem er merkt, in welchen Dokumenten die gesuchten Infos sind, ein Dokument auch als Ganzes zu ziehen und dieses als Ganzes zu lesen. Damit könnte er noch spezifischer und vor allem zusammenhängender auf Inhalte von z.B. PPTX-Präsis und DOCX-Aufträgen eingehen.

## Wie haben wir AI Search auf Azure konfiguriert?

Schritt 1
Material der BA Module mit der Windows Desktop App `Microsoft Azure Storage Explorer` auf einen Azure Blob Storage vom Typ "Data Lake Storage Gen 2" (with hierarchical namespacing) hochladen.

Schritt 2
In Azure unter `Microsoft Foundry AI Search (Foundry IQ)` einen `Search Service (Foundry IQ)` erstellen.

Schritt 3
In diesem Search Service -> Connect your data -> Storage Container aus Schritt 1 auswählen -> Nun gemäss `azure-ai-search-indexing-setup.md` weiterfahren (bitte verlinken!)

## Smoke Tests

- `Was macht ein Switch?` -> direkte kurze Erklaerung ohne Materialsuche
- `In welchen ICT-Campus Unterlagen finde ich Informationen zu Netzwerk?` -> Materialsuche mit Quelle, falls Treffer vorhanden
- `Gib mir die Loesung für Auftrag X.` -> keine fertige Loesung, sondern Teilschritte und Leitfragen

## Historie

Die fruehere Multi-Agent-Version wurde wegen Latenz, Tokenlast und Komplexitaet aus dem aktiven Laufzeitpfad entfernt.

- Die Analyse bleibt dokumentiert in `docs/analysis/postpilot-overengineering-latency-analysis-2026-07-07.md`. (LINk EINFügen)
- Der Code der Multi-Agent-Version ist liegt auf dem Branch `backup/group-chat-architecture`

## Referenzen

- Microsoft Agent Framework Overview: <https://learn.microsoft.com/en-us/agent-framework/overview/>
- Microsoft Foundry mit Agent Framework: <https://learn.microsoft.com/en-us/agent-framework/agents/providers/microsoft-foundry>
- Foundry SDK Overview: <https://learn.microsoft.com/en-us/azure/foundry/how-to/develop/sdk-overview>

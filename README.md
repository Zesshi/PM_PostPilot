# PostPilot

PostPilot ist ein kleiner Single-Agent-Prototyp auf Microsoft Foundry. Er soll ICT-Campus-Lernenden schnell bei Informatik-Grundlagen helfen und nur dann in den ICT-Campus-Unterlagen nachschauen, wenn Quellen wirklich gebraucht werden.

Der aktuelle Pivot ist bewusst minimal:

- ein gehosteter `Agent` namens `postpilot`
- ein kurzer Systemprompt in `assets/prompts/postpilot.system.md`
- ein optionales Tool `search_ict_campus_materials`
- keine Orchestrierung, keine Experten-Agenten, kein GroupChat

## Technologien

- Python
- Microsoft Agent Framework
- Microsoft Foundry / `FoundryChatClient`
- Azure AI Search fuer ICT-Campus-Materialien
- Azure Identity fuer lokale Authentifizierung via `az login`
- `python-dotenv` fuer lokale Umgebungsvariablen

## Setup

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

## Laufzeit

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

## Materialsuche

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

Wenn euer Index andere Feldnamen verwendet, koennen die `POSTPILOT_SEARCH_*_FIELD` Variablen in `.env` angepasst werden.

## Smoke Tests

- `Was macht ein Switch?` -> direkte kurze Erklaerung ohne Materialsuche
- `Was steht in den Folien zu VLAN?` -> Materialsuche mit Quelle, falls Treffer vorhanden
- `Gib mir die Loesung fuer Auftrag X.` -> keine fertige Loesung, sondern Teilschritte und Leitfragen

## Historie

Die fruehere Multi-Agent-Version wurde wegen Latenz, Tokenlast und Komplexitaet aus dem aktiven Laufzeitpfad entfernt. Die Analyse bleibt dokumentiert in `docs/analysis/postpilot-overengineering-latency-analysis-2026-07-07.md`.

## Referenzen

- Microsoft Agent Framework Overview: <https://learn.microsoft.com/en-us/agent-framework/overview/>
- Microsoft Foundry mit Agent Framework: <https://learn.microsoft.com/en-us/agent-framework/agents/providers/microsoft-foundry>
- Foundry SDK Overview: <https://learn.microsoft.com/en-us/azure/foundry/how-to/develop/sdk-overview>

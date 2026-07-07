# Postpilot

Kleines Python-Starterprojekt fuer Experimente mit dem neuen Microsoft Agent Framework auf Microsoft Foundry.

Die aktuelle Codebasis verwendet bereits `FoundryChatClient` aus dem neuen Foundry-Provider des Microsoft Agent Frameworks. Das passt auch zur Richtung aus der Praesentation: Agents laufen auf Microsoft Foundry, Modelle werden ueber ein Deployment im Projekt angesprochen, und Governance sowie Tooling werden ueber die neue Agent-/Foundry-Welt gedacht.

## Projektstatus

Dieses Repository ist momentan ein einfacher Prototyp. Ziel ist es, die Grundlagen fuer einen Agenten auf Microsoft Foundry bereitzustellen und das Projekt Schritt fuer Schritt weiter auszubauen.

Aktuell vorhanden:

- Python-Skript als Einstiegspunkt: `main.py`
- `.env.example` fuer die wichtigsten Umgebungsvariablen
- `requirements.txt` fuer die lokale Installation aller benoetigten Pakete

## Verwendete Technologien

- Python
- Microsoft Agent Framework
- Microsoft Foundry / FoundryChatClient
- Azure Identity fuer lokale Authentifizierung via `az login`
- `python-dotenv` fuer lokale Umgebungsvariablen

## Voraussetzungen

Vor dem Start solltest du Folgendes installiert haben:

- Python 3.10 oder neuer
- Azure CLI
- Zugriff auf ein Microsoft Foundry Projekt
- Ein bereitgestelltes Modell-Deployment in deinem Foundry-Projekt

## Lokales Setup

### 1. Virtuelle Umgebung anlegen

```powershell
python -m venv .venv
```

### 2. Virtuelle Umgebung aktivieren

```powershell
.venv\Scripts\Activate.ps1
```

### 3. Alle Abhaengigkeiten aus `requirements.txt` installieren

```powershell
pip install -r requirements.txt
```

### 4. Azure Login durchfuehren

Lokal verwendet das Projekt `DefaultAzureCredential`. Fuer die Entwicklung reicht in der Regel ein gueltiger Azure-Login:

```powershell
az login
```

### 5. Umgebungsvariablen setzen

Kopiere die Beispiel-Datei und trage deine Werte ein:

```powershell
Copy-Item .env.example .env
```

Aktuell werden diese Variablen verwendet:

- `FOUNDRY_PROJECT_ENDPOINT`
- `AZURE_AI_MODEL_DEPLOYMENT_NAME`
- `POSTPILOT_AZURE_FILES_SHARE_NAME`
- `POSTPILOT_SEARCH_ENDPOINT`
- `POSTPILOT_SEARCH_INDEX_NAME`
- `POSTPILOT_SEARCH_API_KEY` optional fuer MVP/lokale Tests
- `POSTPILOT_SEARCH_CONTENT_FIELD`
- `POSTPILOT_SEARCH_TITLE_FIELD`
- `POSTPILOT_SEARCH_SOURCE_FIELD`
- `POSTPILOT_SEARCH_CONTENT_TYPE_FIELD`
- `POSTPILOT_SEARCH_FILTER_MODE`

Beispiel:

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

### Knowledge-Anbindung

`study-expert-theory` und `study-expert-assignments` verwenden dieselbe Retrieval-Schiene:

- Azure Files SMB Share als Rohdatenquelle fuer Unterrichtsmaterialien
- Azure AI Search Index als Laufzeit-Suchschicht
- gemeinsames Python Function Tool in `document_retrieval.py`
- gemeinsame Skill-Regeln in `assets/skills/source-grounded-document-expert/SKILL.md`

Der Azure-Portal-Wizard erzeugt fuer den gemeinsamen Index typischerweise diese Felder. Standardmaessig erwartet PostPilot:

- `chunk`: Chunk-Text
- `title`: Quelldatei
- `storage_path`: Pfad oder URL zur Quelle
- `content_type`: MIME-Type der Quelle
- `slide_number`: Foliennummer, falls vorhanden
- `heading`: Abschnitt/Ueberschrift, falls vorhanden

Die Trennung zwischen `study-expert-theory` und `study-expert-assignments` passiert im MVP ueber `storage_path`: PPTX/PPT fuer Theorie, DOCX/DOC fuer Auftraege. Wenn euer Search-Index andere Feldnamen verwendet, koennen diese ueber die optionalen `POSTPILOT_SEARCH_*_FIELD` Variablen aus `.env.example` ueberschrieben werden.

## Projekt starten

### Lokaler Agent-Host

```powershell
python .\main.py
```

Der lokale Host startet einen Responses-kompatiblen Agent-Server. Prompt-Aenderungen in `assets/prompts/*.md` werden nach einem Neustart des Prozesses direkt wirksam, ohne dass du nach Foundry deployen musst.

Einzelnen Testprompt senden:

```powershell
python .\main.py
```

Danach kannst du den Agenten lokal ueber den Agent Inspector oder ueber einen lokalen Invoke-Flow testen. Die schnellste Runde fuer Prompt-Tuning ist VS Code mit Foundry Toolkit.

### Lokales Testen in VS Code

Das Repo bringt bereits eine Debug-Konfiguration und Tasks fuer den lokalen Host mit:

- `F5` startet den lokalen Agent auf `http://localhost:8088`
- der Task haengt `debugpy` an `main.py`
- der Agent Inspector wird ueber die vorhandenen VS-Code-Tasks geoeffnet

Empfohlener Prompt-Loop:

1. Prompt-Datei aendern
2. laufenden Debug-Run stoppen
3. `F5` erneut starten
4. denselben Testprompt im Agent Inspector erneut senden

### Alternative mit `azd`

```powershell
azd ai agent run
```

In einem zweiten Terminal:

```powershell
azd ai agent invoke --local "Erklaere mir kurz, was ein Router ist."
```

## Entwicklerhinweise

### Neue Pakete immer nachziehen

Wenn ein Entwickler ein neues Python-Paket installiert, muss anschliessend auch die `requirements.txt` aktualisiert werden, damit das Team mit demselben Stand arbeitet.

Empfohlener Ablauf:

```powershell
pip install <paketname>
pip freeze > requirements.txt
```

Ohne diesen Schritt fehlen anderen Entwicklern oder in neuen Umgebungen spaeter genau diese Abhaengigkeiten.

### Hinweis zum aktuellen Stand

Das Projekt ist noch nicht vollstaendig implementiert. Das aktuelle Skript ist eher ein Startpunkt fuer die weitere Migration und Implementierung mit dem neuen Microsoft Agent Framework SDK.

## Orientierung zum neuen SDK

Zur Einordnung fuer die naechsten Schritte:

- Fuer Foundry-Projektendpunkte wird im neuen Setup `FoundryChatClient` verwendet.
- Die Foundry-spezifischen Python-Komponenten liegen inzwischen im Paket `agent-framework-foundry`.
- Lokale Entwicklung laeuft aktuell ueber `DefaultAzureCredential`, spaeter kann fuer produktive Umgebungen auf Managed Identity umgestellt werden.

## Nuetzliche Referenzen

- Microsoft Agent Framework Overview: <https://learn.microsoft.com/en-us/agent-framework/overview/>
- Microsoft Foundry mit Agent Framework: <https://learn.microsoft.com/en-us/agent-framework/agents/providers/microsoft-foundry>
- Foundry SDK Overview: <https://learn.microsoft.com/en-us/azure/foundry/how-to/develop/sdk-overview>

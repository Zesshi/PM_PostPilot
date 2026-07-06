# Postpilot

Kleines Python-Starterprojekt fuer Experimente mit dem neuen Microsoft Agent Framework auf Microsoft Foundry.

Die aktuelle Codebasis verwendet bereits `FoundryChatClient` aus dem neuen Foundry-Provider des Microsoft Agent Frameworks. Das passt auch zur Richtung aus der Praesentation: Agents laufen auf Microsoft Foundry, Modelle werden ueber ein Deployment im Projekt angesprochen, und Governance sowie Tooling werden ueber die neue Agent-/Foundry-Welt gedacht.

## Projektstatus

Dieses Repository ist momentan ein einfacher Prototyp. Ziel ist es, die Grundlagen fuer einen Agenten auf Microsoft Foundry bereitzustellen und das Projekt Schritt fuer Schritt weiter auszubauen.

Aktuell vorhanden:

- Python-Skript als Einstiegspunkt: `agent-framework.py`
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

Lokal verwendet das Projekt aktuell `AzureCliCredential`. Deshalb muss vor dem Start ein gueltiger Azure-Login vorhanden sein:

```powershell
az login
```

### 5. Umgebungsvariablen setzen

Kopiere die Beispiel-Datei und trage deine Werte ein:

```powershell
Copy-Item .env.example .env
```

Aktuell werden diese Variablen verwendet:

- `PROJECT_ENDPOINT`
- `MODEL_DEPLOYMENT_NAME`

Beispiel:

```env
PROJECT_ENDPOINT=https://<your-project>.services.ai.azure.com
MODEL_DEPLOYMENT_NAME=gpt-4o-mini
```

## Projekt starten

```powershell
python .\agent-framework.py
```

Einzelnen Testprompt senden:

```powershell
python .\agent-framework.py "Erklaere mir kurz, was ein Router ist."
```

Interaktive Session starten:

```powershell
python .\agent-framework.py --interactive
```

Die Session kann mit `exit` oder `quit` beendet werden.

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
- Lokale Entwicklung laeuft aktuell ueber `AzureCliCredential`, spaeter kann fuer produktive Umgebungen auf Managed Identity umgestellt werden.

## Nuetzliche Referenzen

- Microsoft Agent Framework Overview: <https://learn.microsoft.com/en-us/agent-framework/overview/>
- Microsoft Foundry mit Agent Framework: <https://learn.microsoft.com/en-us/agent-framework/agents/providers/microsoft-foundry>
- Foundry SDK Overview: <https://learn.microsoft.com/en-us/azure/foundry/how-to/develop/sdk-overview>

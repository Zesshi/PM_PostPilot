# Prompt Storage

Die Systemprompts werden in diesem Projekt bewusst als Dateien abgelegt und nicht fest im Python-Code verdrahtet.

Gruende:

- bessere Versionierung in Git
- einfachere Reviews bei Prompt-Aenderungen
- sauberere Trennung zwischen Code und Verhalten
- mehrere Prompt-Versionen pro Agent sind spaeter leicht moeglich

## Konvention

- Dateiname: `<agent-name>.system.md`
- Encoding: UTF-8
- Inhalt: nur die eigentlichen Instruktionen fuer den Agenten

## Aktuelle Prompt-Dateien

- `study-orchestrator.system.md`
- `study-expert-theory.system.md`
- `study-expert-assignments.system.md`
- `study-expert-knowledge.system.md`
- `study-expert-coach.system.md`

## Nutzung im Python-Code

```python
from pathlib import Path

prompt_path = Path("assets/prompts/study-orchestrator.system.md")
instructions = prompt_path.read_text(encoding="utf-8").strip()
```

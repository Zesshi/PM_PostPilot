# Prompt Storage

Der Systemprompt wird in diesem Projekt bewusst als Datei abgelegt und nicht fest im Python-Code verdrahtet.

Gruende:

- bessere Versionierung in Git
- einfachere Reviews bei Prompt-Aenderungen
- sauberere Trennung zwischen Code und Verhalten
- Prompt-Aenderungen bleiben reviewbar, ohne den Python-Code anzufassen

## Konvention

- Dateiname: `postpilot.system.md`
- Encoding: UTF-8
- Inhalt: nur die eigentlichen Instruktionen fuer den Agenten

## Aktuelle Prompt-Datei

- `postpilot.system.md`

## Nutzung im Python-Code

```python
from pathlib import Path

prompt_path = Path("assets/prompts/postpilot.system.md")
instructions = prompt_path.read_text(encoding="utf-8").strip()
```

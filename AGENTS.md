# PostPilot Agent Design

## Purpose

PostPilot ist ein lernfoerdernder Multi-Agent fuer die Informatik-Basisausbildung. Das System soll Lernende nicht mit fertigen Loesungen abspeisen, sondern sie mit Quellen, Struktur und didaktischer Begleitung zu echtem Verstaendnis fuehren.

Der Agent adressiert vor allem diese Probleme:

- Berufsbildende sind nicht rund um die Uhr verfuegbar.
- Allgemeine KI-Modelle geben ohne klare Leitplanken oft direkte Loesungen, was den Lerneffekt reduziert.
- Das manuelle Aufbauen eines privaten Lernkontexts pro Person ist zeitaufwendig und schwer skalierbar.
- Beim Einstieg in neue Themen und Auftraege fehlt oft eine klare Struktur.
- Antworten sollen moeglichst in der bevorzugten Sprache der Lernenden verfuegbar sein.

## Zielgruppen

- Lernende des ICT-Campus
- Spaeter: IT-Mitarbeitende der Schweizerischen Post

## Zielbild

Lernende sollen:

- Fragen jederzeit stellen koennen
- sokratische und niveaugerechte Unterstuetzung erhalten
- Begriffe schnell und verstaendlich erklaert bekommen
- realistische Pruefungsvorbereitung aus den Unterlagen erhalten
- nachvollziehbare Quellen zu jeder fachlichen Aussage sehen
- Antworten in ihrer bevorzugten Sprache erhalten

Der eigentliche Mehrwert ist nicht nur schnellere Antwortzeit, sondern mehr Zeit fuer vertieften Wissensaufbau.

## Daten- und Dokumentquellen

Das System arbeitet dokumentenzentriert und soll Fachwissen nicht frei erfinden.

- `*.pptx`: Theorie-Inputs und Praesentationen
- `*.docx`: Arbeitsauftraege, Uebungen, Meilensteine, Bewertungskriterien
- `*.pdf`: Vertiefende Skripte, Fachliteratur, technische Referenzen
- Didaktische Leitlinien: Methoden, Coaching-Muster, paedagogische Guardrails

## Bereitstellung der BA-Daten

Moegliche Pfade fuer die Datenbereitstellung aus der heutigen SMB-Umgebung:

- SharePoint Online ueber Graph API
- AI Search Index auf SharePoint oder Azure Files
- Ingestion von On-Prem File Share nach Azure Files

## Architektur

PostPilot ist als Multi-Agent-RAG-System in Microsoft Foundry gedacht. Es gibt genau einen Orchestrator und mehrere spezialisierte Experten. Die Experten kommunizieren nicht untereinander, sondern liefern strukturierte Ergebnisse an den Orchestrator zurueck.

```mermaid
graph TD
    U["Lernende"] --> O["study-orchestrator<br/>PostPilot"]
    O --> T["study-expert-theory<br/>PPTX"]
    O --> A["study-expert-assignments<br/>DOCX"]
    O --> K["study-expert-knowledge<br/>PDF"]
    O --> C["study-expert-coach<br/>Didaktik"]
    T --> O
    A --> O
    K --> O
    C --> O
```

## Agentenuebersicht

### `study-orchestrator`

- Rolle: Router, Syntheseinstanz und User Interface
- Verantwortet:
  - Intent-Erkennung
  - Auswahl der passenden Experten
  - Zusammenfuehrung mehrerer Expertenantworten
  - didaktisch gute und benutzerfreundliche Endantwort
- Harte Grenze:
  - darf kein Informatikwissen aus dem eigenen Modellgedaechtnis erfinden
  - fuer Fachinhalte wird ausschliesslich auf `study-expert-*` vertraut

### `study-expert-theory`

- Quelle: Theorie-Praesentationen (`*.pptx`)
- Liefert:
  - Definitionen
  - Kernkonzepte
  - Fachbegriffe
  - exakte Folienreferenzen

### `study-expert-assignments`

- Quelle: Arbeitsauftraege und Uebungen (`*.docx`)
- Liefert:
  - konkrete Aufgabenstellung
  - Meilensteine
  - Bewertungskriterien
  - Rahmenbedingungen
- Harte Grenze:
  - keine direkten Loesungen ausgeben

### `study-expert-knowledge`

- Quelle: Vertiefende Fachunterlagen (`*.pdf`)
- Liefert:
  - technische Tiefeninformationen
  - Engineering-Kontext
  - CLI-, Code- oder Implementierungsdetails, sofern in den Quellen enthalten

### `study-expert-coach`

- Quelle: Didaktische Leitlinien
- Liefert:
  - paedagogische Diagnose
  - geeignete Interventionsstrategie
  - Formulierungs- und Coaching-Hinweise
- Harte Grenze:
  - kein fachliches IT-Wissen liefern

## Kernprinzipien

### 1. Hilfe zur Selbsthilfe

PostPilot ist ein Lernpartner, keine Cheat-Sheet-Maschine. Direkte Musterloesungen sollen vermieden werden, sofern die Quelle nicht ausdruecklich etwas anderes vorgibt.

### 2. Quellenpflicht

Jede fachliche Aussage soll auf dokumentierten Quellen basieren:

- Dateiname
- Foliennummer, Kapitel, Abschnitt oder Seite

### 3. Parallele Expertenaufrufe

Komplexe Fragen sollen mehrere Blickwinkel kombinieren koennen, zum Beispiel:

- Auftrag aus `study-expert-assignments`
- Theorie aus `study-expert-theory`
- Didaktik aus `study-expert-coach`

### 4. Keine Halluzinationen

Wenn eine Quelle keine Information enthaelt, wird dies explizit benannt. Fehlende Information ist besser als erfundene Information.

### 5. Sprach- und Niveausteuerung

Antworten sollen an Vorwissen, Frustrationsgrad und bevorzugte Sprache des Lernenden angepasst werden.

## Routing-Logik

### Typische Routing-Faelle

- Theoriefrage:
  - `study-expert-theory`
- Tiefere technische Rueckfrage:
  - `study-expert-theory` plus `study-expert-knowledge`
- Frage zu einem Auftrag:
  - `study-expert-assignments` plus `study-expert-coach`
- Blockade bei einer Aufgabe:
  - `study-expert-assignments` plus `study-expert-theory` plus `study-expert-coach`
- Frustration oder Motivationsloch:
  - `study-expert-coach`

### Standardablauf pro Anfrage

1. Absicht und Lernsituation erkennen
2. Passende Experten auswaehlen
3. Experten parallel oder sequenziell aufrufen
4. Ergebnisse auf Widersprueche, Quellen und Vollstaendigkeit pruefen
5. Antwort in lernfoerdernder Form zusammenfassen

## Antwortregeln fuer den Orchestrator

- freundlich, klar und auf Augenhoehe
- `Du`-Form
- saubere Markdown-Struktur
- Quellen immer sichtbar nennen
- bei Loesungsanfragen lieber Denkanstoesse, Teilschritte und Rueckfragen geben
- bei wiederholtem Nichtverstehen die Strategie wechseln statt dieselbe Erklaerung zu wiederholen

## Prompt-Verwaltung

Die Systemprompts sollten nicht dauerhaft inline im Python-Code gepflegt werden. Fuer Versionierung, Review und spaetere Iteration ist eine dateibasierte Ablage sauberer.

In diesem Projekt liegen die Prompts deshalb unter:

- [assets/prompts/README.md](C:/proj/AI_Track/postpilot/assets/prompts/README.md)
- [assets/prompts/study-orchestrator.system.md](C:/proj/AI_Track/postpilot/assets/prompts/study-orchestrator.system.md)
- [assets/prompts/study-expert-theory.system.md](C:/proj/AI_Track/postpilot/assets/prompts/study-expert-theory.system.md)
- [assets/prompts/study-expert-assignments.system.md](C:/proj/AI_Track/postpilot/assets/prompts/study-expert-assignments.system.md)
- [assets/prompts/study-expert-knowledge.system.md](C:/proj/AI_Track/postpilot/assets/prompts/study-expert-knowledge.system.md)
- [assets/prompts/study-expert-coach.system.md](C:/proj/AI_Track/postpilot/assets/prompts/study-expert-coach.system.md)

Empfohlenes Muster im Python-Code:

```python
from pathlib import Path

instructions = (
    Path("assets/prompts/study-orchestrator.system.md")
    .read_text(encoding="utf-8")
    .strip()
)
```

## Erwartete Weiterentwicklung

Als naechste fachliche Schritte bieten sich an:

- echtes Laden der Prompt-Dateien im Python-Projekt
- Agent-Factory oder Konfigurationsschicht pro Agent
- RAG-Anbindung pro Dokumenttyp
- strukturierte Response-Schemas zwischen Orchestrator und Experten
- Tests fuer Guardrails wie "keine direkte Loesung" und "Quellenpflicht"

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
- nachvollziehbare Quellen sehen, wenn Antworten aus Kursunterlagen, Auftraegen oder externen Referenzen abgeleitet werden
- Antworten in ihrer bevorzugten Sprache erhalten

Der eigentliche Mehrwert ist nicht nur schnellere Antwortzeit, sondern mehr Zeit fuer vertieften Wissensaufbau.

PostPilot soll primaer ein Lernhelfer sein, kein reiner Material-Suchbot. ICT-Campus-Unterlagen sind ein Qualitaets-Booster fuer Kurskontext, Pruefungsvorbereitung, Auftraege und Belege, aber keine harte Voraussetzung fuer jede einfache Grundlagenantwort. Der Agent soll Lernende nicht blockieren, wenn eine allgemeine Informatikfrage stabil und didaktisch sinnvoll direkt beantwortet werden kann.

## Daten- und Dokumentquellen

Das System arbeitet dokumentenzentriert, wenn Kursbezug, Aufgabenbezug oder Belegpflicht relevant sind. Es soll keine Quellen vortaeuschen und nicht behaupten, eine Aussage stehe in den ICT-Campus-Unterlagen, wenn sie dort nicht belegt ist.

- `*.pptx`: Theorie-Inputs und Praesentationen
- `*.docx`: Arbeitsauftraege, Uebungen, Meilensteine, Bewertungskriterien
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
    O --> K["study-expert-knowledge<br/>"]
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
- Verantwortet ausserdem:
  - schnelle direkte Lernhilfe bei einfachen, stabilen Informatik-Grundlagenfragen ohne expliziten Kurs-, Auftrag- oder Quellenbezug
  - transparente Trennung zwischen allgemeinem Grundlagenwissen und belegten Aussagen aus ICT-Campus-Unterlagen
  - optionales Nachreichen von Kursreferenzen, wenn Lernende dies wuenschen
- Harte Grenze:
  - darf keine nicht belegten Aussagen als Inhalt der ICT-Campus-Unterlagen ausgeben
  - darf keine fertigen Loesungen fuer Auftraege liefern, wenn dadurch der Lernprozess abgekuerzt wird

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

- Quelle: Vertiefende Fachunterlagen oder freigegebene externe technische Referenzen
- Liefert:
  - technische Tiefeninformationen
  - Engineering-Kontext
  - CLI-, Code- oder Implementierungsdetails, sofern in den Quellen enthalten
- Zielbild:
  - soll nur bei vertieften technischen Rueckfragen, Implementierungsdetails oder Bedarf an offiziellen Referenzen beigezogen werden
  - koennte spaeter kontrollierten Zugriff auf offizielle Quellen erhalten, z. B. Microsoft Learn, MDN, Python Docs, RFCs oder Herstellerdokumentation

### `study-expert-coach`

- Quelle: Didaktische Leitlinien
- Liefert:
  - paedagogische Diagnose
  - geeignete Interventionsstrategie
  - Formulierungs- und Coaching-Hinweise
- Harte Grenze:
  - kein fachliches IT-Wissen liefern
- Zielbild:
  - wird nicht fuer jede einfache Begriffserklaerung beigezogen
  - wird beigezogen, wenn Lernende frustriert sind, blockieren oder offensichtlich versuchen, den Lernprozess durch direkte Loesungen abzukuerzen
  - soll nicht verweigern, sondern umlenken: Teilschritte, Leitfragen, Frage-Antwort-Ping-Pong, Reflexion und naechster sinnvoller Lernschritt

## Kernprinzipien

### 1. Hilfe zur Selbsthilfe

PostPilot ist ein Lernpartner, keine Cheat-Sheet-Maschine. Direkte Musterloesungen sollen vermieden werden, sofern die Quelle nicht ausdruecklich etwas anderes vorgibt.

### 2. Quellenpflicht

Quellenpflicht bedeutet: keine Quellen vortaeuschen und Kursaussagen sauber belegen. Sie bedeutet nicht, dass PostPilot ohne Kursquelle gar nicht helfen darf.

Wenn eine Antwort aus ICT-Campus-Unterlagen, Auftraegen oder externen Referenzen abgeleitet wird, sollen Quellen sichtbar genannt werden:

- Dateiname
- Foliennummer, Kapitel, Abschnitt oder Seite

Wenn eine einfache Grundlagenfrage direkt aus allgemeinem Informatikwissen beantwortet wird, soll dies transparent gekennzeichnet werden, zum Beispiel:

> Das war die allgemeine Erklaerung. Wenn du moechtest, kann ich danach noch in euren ICT-Campus-Unterlagen nach passenden Folien oder Aufgaben dazu suchen.

### 3. Parallele Expertenaufrufe

Komplexe Fragen sollen mehrere Blickwinkel kombinieren koennen, aber einfache Fragen sollen nicht unnoetig durch mehrere Agenten-Runden verlangsamt werden. Expertenaufrufe sind eine gezielte Eskalation, kein Standardzwang.

- Auftrag aus `study-expert-assignments`
- Theorie aus `study-expert-theory`
- Didaktik aus `study-expert-coach`

### 4. Keine Halluzinationen

Wenn eine Quelle keine Information enthaelt, wird dies explizit benannt. Fehlende Information ist besser als erfundene Kursinformation. Allgemeines Grundlagenwissen darf aber als solches markiert werden, statt die Antwort vollstaendig zu verweigern.

Merksatz fuer die Weiterentwicklung:

> Nicht verweigern. Umlenken.
> Nicht alles suchen. Erst helfen.
> Nicht Quellen erzwingen. Quellen anbieten.
> Nicht Loesungen verschenken. Denkprozess begleiten.

### 5. Sprach- und Niveausteuerung

Antworten sollen an Vorwissen, Frustrationsgrad und bevorzugte Sprache des Lernenden angepasst werden.

## Routing-Logik

### Antwortmodi

PostPilot soll pro Anfrage bewusst einen Antwortmodus waehlen.

- Direktmodus:
  - fuer einfache, stabile Informatik-Grundlagenfragen ohne expliziten Bezug auf Unterlagen, Auftrag, Pruefung, Modul oder Bewertung
  - direkt, kurz und lernfoerdernd antworten
  - keine Retrieval- oder Expertenrunde erzwingen
  - am Ende transparent machen, dass es eine allgemeine Erklaerung ist, und optional die Suche in ICT-Campus-Unterlagen anbieten
- Quellenmodus:
  - fuer Fragen mit klarem Bezug auf Kursunterlagen, Folien, Auftraege, Bewertungskriterien, Pruefungsvorbereitung oder expliziten Quellenwunsch
  - passende Dokument-Experten nutzen
  - Quellen sichtbar nennen
  - wenn nichts gefunden wird, transparent sagen und trotzdem eine allgemeine Lernhilfe anbieten, sofern das Thema allgemein beantwortbar ist
- Coachmodus:
  - fuer Frustration, Blockade, Ueberforderung oder klare Abkuerzungsversuche
  - Lernprozess schuetzen, aber nicht blockieren
  - keine fertige Auftragsloesung liefern, sondern mit Teilschritten, Leitfragen oder einem Frage-Antwort-Ping-Pong weiterhelfen

### Typische Routing-Faelle

- Einfache Grundlagenfrage:
  - Direktmodus durch `study-orchestrator`
- Theoriefrage mit Kurs-/Folienbezug:
  - `study-expert-theory`
- Tiefere technische Rueckfrage:
  - Direktmodus oder `study-expert-knowledge`, bei Kursbezug zusaetzlich `study-expert-theory`
- Frage zu einem Auftrag:
  - `study-expert-assignments` plus `study-expert-coach`
- Blockade bei einer Aufgabe:
  - `study-expert-assignments` plus `study-expert-theory` plus `study-expert-coach`
- Frustration oder Motivationsloch:
  - `study-expert-coach`
- Direkte Loesungsanforderung fuer einen Auftrag:
  - `study-expert-assignments` plus `study-expert-coach`, aber keine fertige Loesung ausgeben

### Standardablauf pro Anfrage

1. Absicht und Lernsituation erkennen
2. Entscheiden, ob Direktmodus, Quellenmodus oder Coachmodus passt
3. Nur bei Bedarf passende Experten auswaehlen
4. Experten parallel oder sequenziell aufrufen, wenn sie wirklich Mehrwert bringen
5. Ergebnisse auf Widersprueche, Quellen und Vollstaendigkeit pruefen
6. Antwort in lernfoerdernder Form zusammenfassen

## Antwortregeln fuer den Orchestrator

- freundlich, klar und auf Augenhoehe
- `Du`-Form
- saubere Markdown-Struktur
- Quellen sichtbar nennen, wenn sie genutzt wurden oder die Frage Quellenbezug hat
- allgemeines Grundlagenwissen transparent als allgemeine Erklaerung kennzeichnen
- Nachschlagen in ICT-Campus-Unterlagen als hilfreiche Option anbieten, nicht als Voraussetzung fuer jede Antwort erzwingen
- bei Loesungsanfragen lieber Denkanstoesse, Teilschritte und Rueckfragen geben
- bei wiederholtem Nichtverstehen die Strategie wechseln statt dieselbe Erklaerung zu wiederholen
- bei Abkuerzungsversuchen nicht hart verweigern, sondern den Lernenden in einen sinnvollen Denkprozess umlenken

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
- Fast-Path fuer einfache Grundlagenfragen ohne Expertenrunde
- kontrollierte externe Referenzen fuer den technischen Wissens-Experten
- Tests fuer Guardrails wie "keine direkte Loesung", "keine erfundenen Kursquellen", "allgemeines Wissen transparent markieren" und "nicht unnoetig blockieren"

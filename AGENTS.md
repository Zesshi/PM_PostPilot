# Repository Instructions

After every code changing reply, add a commit message suggestion at the end of the reply:

```commitmessage
[yourmessage]
```

---

# PostPilot Agent Design

## Purpose

PostPilot ist ein lernfoerdernder Single-Agent fuer die Informatik-Basisausbildung. Das System soll Lernende nicht mit fertigen Loesungen abspeisen, sondern schnell, knapp und didaktisch sinnvoll zu echtem Verstaendnis fuehren.

PostPilot soll nicht einfach ein generisches ChatGPT-Frontend sein. Der Mehrwert liegt in:

- schnellem Direktmodus fuer einfache Informatik-Grundlagenfragen
- optionaler Quellenarbeit mit ICT-Campus-Unterlagen
- klarer Trennung zwischen allgemeiner Erklaerung und belegter Kursaussage
- lernfoerdernden Leitfragen statt fertigen Auftragsloesungen

## Zielgruppen

- Lernende des ICT-Campus
- spaeter: IT-Mitarbeitende der Schweizerischen Post

## Architektur

PostPilot besteht aktuell bewusst aus genau einem Agenten:

```mermaid
graph TD
    U["Lernende"] --> P["postpilot"]
    P --> S["CourseMaterialContext<br/>optional"]
    S --> I["Azure AI Search Index<br/>ICT-Campus Materialien"]
```

Es gibt keine Orchestrierung, keine Experten-Agenten und keinen GroupChat mehr. Didaktik, Quellenumgang und Auftrags-Guardrails sind Verhalten des einen Agenten.

## Daten- und Dokumentquellen

Das System arbeitet dokumentenzentriert, wenn Kursbezug, Aufgabenbezug oder Belegpflicht relevant sind. Es soll keine Quellen vortaeuschen und nicht behaupten, eine Aussage stehe in den ICT-Campus-Unterlagen, wenn sie dort nicht belegt ist.

- `*.pptx`: Theorie-Inputs und Praesentationen
- `*.docx`: Arbeitsauftraege, Uebungen, Meilensteine, Bewertungskriterien

Azure Files bleibt die Rohdatenquelle. [CourseMaterialContext](course_context.py) fragt vor der Antwort bei Bedarf den Azure AI Search Index ab. Suchplanung und Antwort nutzen dasselbe Astra-Deployment, ohne native Modell-Tools.

## Antwortmodi

### Direktmodus

Fuer einfache, stabile Informatik-Grundlagenfragen ohne klaren Kurs-, Auftrag-, Pruefungs- oder Quellenbezug:

- direkt antworten
- kurz und lernfoerdernd erklaeren
- keine Materialsuche erzwingen
- am Ende optional anbieten: "Soll ich noch in den ICT-Campus-Unterlagen nachschauen?"

### Quellenmodus

Fuer Fragen zu Folien, Auftraegen, Bewertung, Pruefung, Quellen, Kursunterlagen oder konkreten Dateien:

- die vom Kurskontext bereitgestellten Treffer verwenden
- nur Quellen nennen, die in diesen Treffern stehen
- bei fehlenden Treffern transparent sagen, dass keine passende Stelle gefunden wurde
- danach, falls sinnvoll, als allgemeine Lernhilfe weiterhelfen

### Auftrags- und Coachmodus

Fuer Aufgaben, Blockaden oder Loesungsabkuerzungen:

- keine fertigen Loesungen ausgeben
- mit Teilschritten, Leitfragen und naechstem sinnvollen Schritt helfen
- bei explizitem Auftragsbezug die Unterlagen nachschlagen
- nicht hart verweigern, sondern umlenken

## Kernprinzipien

- Nicht alles suchen. Erst helfen.
- Nicht Quellen erzwingen. Quellen anbieten oder bei klarem Quellenbezug nutzen.
- Nicht Quellen erfinden.
- Nicht Loesungen verschenken. Denkprozess begleiten.
- So wenig Prompt und Tokens wie moeglich, so viel Produktverhalten wie noetig.

## Prompt- und Skill-Verwaltung

Der aktive Systemprompt liegt in:

- `assets/prompts/postpilot.system.md`

Die minimale Material-Policy liegt in:

- `assets/skills/ict-campus-materials/SKILL.md`

Der aktive Runtime-Einstieg ist:

- `main.py`

Historische Multi-Agent-Analyse:

- `docs/analysis/postpilot-overengineering-latency-analysis-2026-07-07.md`

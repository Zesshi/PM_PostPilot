# PostPilot: Overengineering-, Latenz- und Architektur-Analyse

Datum: 2026-07-07, 13:49

## Kurzfazit

Die wichtigste Einordnung vorweg:

**Fuer den aktuellen PostPilot-Usecase wirkt das Setup im jetzigen Stand overengineered.**

Das Projekt ist technisch interessant und architektonisch lehrreich, aber fuer den Hauptnutzen des Produkts derzeit zu schwer:

- einfache Fragen sollten schnell und direkt beantwortet werden
- Retrieval sollte nur bei echtem Quellenbedarf greifen
- didaktisches Verhalten sollte oft ein Antwortmodus sein, nicht automatisch ein eigener teurer Agentenpfad
- Multi-Agent-Orchestrierung sollte eine gezielte Eskalation sein, nicht der gefuehlte Standard

Der aktuelle Zustand liefert daher oft das unguenstige Verhaeltnis:

- mehr Architektur
- mehr Token
- mehr Latenz
- mehr Komplexitaet
- aber nicht mehr wahrgenommenen Nutzwert fuer den Lernenden

In Produkt-Sprache heisst das:

> Im Moment ist PostPilot naeher an einem Architektur-Prototyp als an einem guten, schnellen Lernprodukt.

## Ziel dieser Notiz

Diese Notiz dokumentiert:

1. die zentrale Produkt-Erkenntnis
2. die wichtigsten Log-Belege
3. die zeitliche Analyse der Latenz
4. die Rolle von `gpt-5.1` ohne Reasoning
5. die eigentlichen Bremskloetze
6. die Konsequenz fuer die naechste Architekturentscheidung

Die Analyse stuetzt sich auf:

- `.testruns-jonas/speed-up-1/postpilot-0001.log`
- `.testruns-jonas/speed-up-1/postpilot-0003.log`
- `.testruns-jonas/speed-up-1/postpilot-0005.log`
- `orchestration.py`
- `document_retrieval.py`
- `assets/prompts/study-orchestrator.system.md`
- `assets/prompts/study-expert-theory.system.md`

## Die wichtigste Produkt-Erkenntnis

Die urspruengliche Idee mit Subagents ist fachlich nachvollziehbar:

- klare Verantwortlichkeiten
- sauber getrennte Experten
- bessere Quellenkontrolle
- didaktische Trennung

Aber fuer PostPilot ist die dominante Alltagslast wahrscheinlich viel einfacher:

- kurze Grundlagenfrage
- kurze Rueckfrage zu Theorie
- gelegentliche Suche in Unterlagen
- punktuelle Hilfe bei Blockaden

Genau hier wird der Nachteil der Multi-Agent-Architektur sichtbar:

- schon das Routing kostet eine volle Modellrunde
- jeder Expertenaufruf kostet weitere Modellrunden
- Retrieval vergroessert den Kontext stark
- mehrfaches Reformulieren von Suchanfragen verlaengert die Antwortzeit weiter

Das Resultat:

Ein einfacher direkter Web-LLM-Call fuehlt sich fuer den Nutzer aktuell oft besser an als der spezialisierte PostPilot-Prototyp.

Das ist ernuechternd, aber auch sehr wertvoll:

> Die Erkenntnis ist nicht, dass das Projekt gescheitert ist. Die Erkenntnis ist, dass "multi-agent first" fuer diesen Usecase sehr wahrscheinlich die falsche Default-Strategie ist.

## Beobachtung 1: Selbst der Fast-Path ist noch kein echter Fast-Path

Die Switch-Frage in `postpilot-0001.log` ist der sauberste Beleg dafuer.

### Nutzerfrage

Aus `.testruns-jonas/speed-up-1/postpilot-0001.log:206-220`:

```text
2026-07-07 10:51:55,958 INFO agent_framework: ... 'Was macht ein Switch?'
2026-07-07 10:51:55,958 INFO agent_framework: ... 'Decide what to do next...'
```

Schon hier sieht man:

- die Nutzerfrage geht nicht direkt an einen leichten Antwortpfad
- sie wird zuerst in ein strukturiertes Routing-Schema gepackt

### Token- und Modellkosten

Aus `.testruns-jonas/speed-up-1/postpilot-0001.log:341-354`:

```text
"gen_ai.request.model": "gpt-5"
"gen_ai.usage.input_tokens": 2552
"gen_ai.usage.output_tokens": 841
"gen_ai.usage.reasoning.output_tokens": 512
```

Das ist fuer die Frage `Was macht ein Switch?` viel zu teuer.

Wichtig ist dabei:

- keine Experten wurden gebraucht
- keine Dokumentensuche wurde gebraucht
- trotzdem lief eine volle schwere Orchestrator-Runde

### Zeitliche Einordnung

Aus `.testruns-jonas/speed-up-1/postpilot-0001.log:194-313`:

- Start der Anfrage: `2026-07-07 10:51:55`
- erste sichtbare Assistant-Antwort: `2026-07-07 10:52:23`

Also grob:

- rund `27 Sekunden` fuer eine einfache Grundlagenfrage

### Schlussfolgerung

Der aktuelle Fast-Path ist nur **inhaltlich** ein Fast-Path.

Technisch ist er weiterhin:

- ein grosser Systemprompt
- ein JSON-Entscheidungsmodus
- ein volles LLM-Routing
- mit Reasoning-Token-Verbrauch

Das erklaert sehr gut, warum sich selbst simple Antworten zu langsam anfuehlen.

## Beobachtung 2: `gpt-5.1 ohne reasoning` hat nur den billigen Teil verbessert

Der neue Log zeigt ziemlich klar, warum `5.1 ohne reasoning` gefuehlt kaum geholfen hat:

**Es hat nur den ersten Routing-Schritt leichter gemacht, aber die teuren Teile danach blieben praktisch unveraendert.**

### Erster Routing-Schritt im Orchestrator

Im Trace fuer die Folienfrage lief der Orchestrator auf `gpt-5.1` mit `0` Reasoning-Tokens.

Aus `.testruns-jonas/speed-up-1/postpilot-0005.log:267-274`:

```text
"gen_ai.request.model": "gpt-5.1"
"gen_ai.response.model": "gpt-5.1-2025-11-13"
"gen_ai.usage.input_tokens": 2575
"gen_ai.usage.output_tokens": 70
"gen_ai.usage.reasoning.output_tokens": 0
"next_speaker":"study-expert-theory"
```

Das ist tatsaechlich deutlich leichter als die alten `gpt-5`-Orchestrator-Runden.

### Zeit fuer diese Routing-Entscheidung

Aus `.testruns-jonas/speed-up-1/postpilot-0005.log:124-145` und `.testruns-jonas/speed-up-1/postpilot-0005.log:241-290`:

- Start des Routing-Schritts: `2026-07-07 13:22:46`
- Routing-Antwort: `2026-07-07 13:22:56`

Also:

- rund `9.6 Sekunden` nur fuer die Entscheidung, dass `study-expert-theory` sprechen soll

Das ist bereits fuer einen reinen Routing-Schritt viel zu langsam.

### Warum die gefuehlte Verbesserung klein blieb

Weil danach nicht `gpt-5.1` die schwere Arbeit uebernahm, sondern weiterhin `gpt-5` im Expertenpfad.

## Beobachtung 3: Der eigentliche Bremsklotz sitzt im Theorie-Experten

Direkt nach dem Routing beginnt der teure Teil.

### Erster grosser Experten-Denkblock

Aus `.testruns-jonas/speed-up-1/postpilot-0005.log:1671-1693`:

```text
"name": "chat gpt-5"
"start_time": "2026-07-07T11:22:56.239124Z"
"end_time": "2026-07-07T11:23:05.173199Z"
"gen_ai.request.model": "gpt-5"
"gen_ai.response.model": "gpt-5-2025-08-07"
```

Das bedeutet:

- der Theorie-Experte lief weiterhin auf `gpt-5`
- nicht auf `gpt-5.1`
- und brauchte fast `8.9 Sekunden`, bevor ueberhaupt das erste Tool sinnvoll angestossen wurde

### Dann kommt erst die Suche

Aus `.testruns-jonas/speed-up-1/postpilot-0005.log:1750-1763`:

```text
2026-07-07 13:23:06,686 INFO agent_framework: Function search_theory_materials succeeded.
2026-07-07 13:23:06,687 INFO agent_framework: Function duration: 1.512030s
```

Wichtig:

- die Suche selbst ist nur ca. `1.5 Sekunden`
- das eigentliche Problem liegt also nicht primaer im Search-Backend

## Beobachtung 4: Die Retrieval-Qualitaet ist zu schlecht und blaest den Kontext auf

Die erste Suche liefert sofort irrelevante Treffer.

Aus `.testruns-jonas/speed-up-1/postpilot-0005.log:1768-1774`:

```text
"gen_ai.tool.name": "search_theory_materials"
"gen_ai.tool.call.arguments": "{\"query\": \"Unterschied Bridge vs. Modem; ...\", \"top\": 5}"
```

Dann kommen im Resultat unter anderem:

- `Betriebssystem Installation Win11.pptx`
- `Azure Monitoring - 2026.pptx`
- `HTML & CSS Teil 2.pptx`
- `190VM110 Virtualisierungsmarkt - Lösung2025.pptx`

Genau diese Art von Treffer ist fuer die eigentliche Fachfrage problematisch:

- zu breit
- teils fachlich unpassend
- teilweise nur zufaellige Begriffsueberschneidung

Das fuehrt zu einem klassischen Latenz-Multiplikator:

1. irrelevante Suche
2. grosses Tool-Resultat
3. mehr Kontext im naechsten Modellaufruf
4. Modell reformuliert erneut
5. noch groesserer Kontext
6. noch mehr Zeitverlust

## Beobachtung 5: Der Experte startet deshalb eine zweite, noch teurere Denkrunde

Nach der ersten Suche folgt nicht direkt eine Antwort, sondern ein zweiter grosser Denkblock.

Aus `.testruns-jonas/speed-up-1/postpilot-0005.log:2754-2761`:

```text
"gen_ai.request.model": "gpt-5"
"gen_ai.usage.input_tokens": 4914
"gen_ai.usage.output_tokens": 794
"gen_ai.usage.reasoning.output_tokens": 704
```

Das ist der entscheidende Punkt:

- der Kontext ist jetzt auf `4914` Input-Tokens angewachsen
- der Experte erzeugt wieder `704` Reasoning-Tokens
- und startet nochmals einen Search-Call

### Zeit dieses zweiten Denkblocks

Aus `.testruns-jonas/speed-up-1/postpilot-0005.log:2754-2761` und `.testruns-jonas/speed-up-1/postpilot-0005.log:2813-2826`:

- zweiter grosser Modellblock endet erst kurz vor `13:23:21`
- naechster Search-Call dauert nochmals rund `1.4 Sekunden`

Das heisst:

- nicht die Suche ist der Hauptfeind
- sondern das wiederholte Reagieren des Modells auf grosse Prompt- und Retrieval-Payloads

## Beobachtung 6: Auch der Rueckweg zum Orchestrator bleibt nicht billig

Spaeter im selben Run sieht man nochmals eine groessere Orchestrator-Runde, diesmal fuer die Endentscheidung nach `INFORMATION_NOT_FOUND`.

Aus `.testruns-jonas/speed-up-1/postpilot-0005.log:10048-10055`:

```text
"gen_ai.request.model": "gpt-5.1"
"gen_ai.usage.input_tokens": 3016
"gen_ai.usage.output_tokens": 454
"gen_ai.usage.reasoning.output_tokens": 0
```

Das ist zwar besser als ein schwerer `gpt-5`-Reasoning-Call, aber immer noch gross fuer einen Rueckkanal, der im Wesentlichen sagt:

- passende Folien nicht gefunden
- jetzt allgemeine Erklaerung liefern

## Beobachtung 7: Der Blockade-/Auftragsfall triggert strukturell genau den schweren Pfad

Der Auftrag-Blockade-Prompt ist genau die Sorte Anfrage, bei der Multi-Agent-Routing theoretisch Sinn haben kann.

Aus `.testruns-jonas/speed-up-1/postpilot-0003.log:23363-23371`:

```text
Ich bin beim Auftrag blockiert und weiss nicht, wo ich anfangen soll.
Erklaer mir nicht einfach die Loesung, sondern hilf mir Schritt fuer Schritt
anhand des Auftrags und der passenden Theorie.

Auftrag: P06 Kabelkategorien Auftrag.docx
```

Das ist kein trivialer Fall. Hier ist klar:

- Auftragsbezug
- Theoriebezug
- didaktischer Coaching-Wunsch

Gerade deshalb ist diese Anfrage interessant:

Wenn selbst einfache Fragen schon den schweren Orchestrator nehmen und komplexe Fragen dann zusaetzlich mehrere Experten benoetigen, dann fehlt aktuell ein guenstiger Alltagsmodus.

## Warum sich das Produkt aktuell "schlechter als Gemini Web UI" anfuehlt

Das liegt nicht daran, dass die Modelle prinzipiell schlechter waeren.

Es liegt an der Systemform.

Ein direkter Web-LLM-Aufruf hat fuer einfache Fragen oft:

- einen viel kleineren unsichtbaren Steuerkontext
- keine explizite Agenten-Orchestrierung
- kein strukturiertes JSON-Routing
- keine Experten-Delegation
- keine Retrieval-Reformulierungsschleifen

PostPilot hat aktuell oft:

- langen Systemprompt
- Orchestrator als Pflichtstation
- teure Modellentscheidung vor jeder eigentlichen Hilfe
- Experten mit strengen JSON-Schemas
- Retrieval-Payloads mit viel irrelevanter Masse

Deshalb fuehlt sich ein einfacher Web-Agent momentan oft besser an:

- weniger Architektur
- mehr Direktheit
- geringere Wartezeit

## Die eigentlichen Bremskloetze

Die wichtigste praktische Schlussfolgerung:

Der `gpt-5.1`-Versuch war nicht nutzlos, aber er hat nur den billigen Kopf des Flows verbessert.

Die teuren Schritte sind weiterhin:

1. langes Orchestrator-Setup vor dem ersten Routing
2. Experten, die weiter auf `gpt-5` laufen
3. sehr grosse und teils irrelevante Retrieval-Payloads
4. mehrfache Reformulierungssuchen innerhalb desselben Expertenlaufs

## Code-Einordnung

Die Log-Befunde passen gut zur aktuellen Projektstruktur.

### `orchestration.py`

Hier liegt die zentrale Group-Chat-Assemblierung.

Wirkung auf die Latenz:

- Orchestrator ist immer im Spiel
- Teilnehmer und Group-Chat-Struktur sind bereits fuer komplexe Faelle ausgelegt
- der Einstiegspfad wirkt dadurch schwerer als fuer Alltagsfragen notwendig

### `assets/prompts/study-orchestrator.system.md`

Der Orchestrator-Prompt ist inhaltlich gut gemeint und fachlich sehr brauchbar.

Aber er enthaelt viel gleichzeitig:

- Produktrolle
- Routing
- Fast-Path-Regeln
- Guardrails
- Quellenregeln
- Coachregeln
- Stilregeln
- Group-Chat-Hinweise

Fuer Produktqualitaet mag das sinnvoll wirken.
Fuer Latenz ist es teuer.

### `assets/prompts/study-expert-theory.system.md`

Auch der Theorie-Experte ist stark reglementiert:

- Retrieval zuerst
- nur quellengebunden
- valides JSON
- viele Felder
- Konfliktlogik
- Vollstaendigkeitsregeln

Das verbessert theoretisch Kontrolle, macht aber den Pfad laenger und tokenintensiver.

### `document_retrieval.py`

Der Retrieval-Teil scheint aktuell zu viele und zu grosse Inhalte zurueckzugeben.

Das ist kritisch, weil jeder Tool-Call so zum Input fuer die naechste Modellrunde wird.

## Was diese Analyse nicht sagt

Diese Analyse sagt nicht:

- Multi-Agent ist immer falsch
- Subagents sind generell unbrauchbar
- Foundry ist ungeeignet

Sie sagt etwas viel nuetzlicheres:

> Fuer den dominanten PostPilot-Alltagsfall ist das aktuelle Setup wahrscheinlich zu schwer.

Das ist eine Produkt-Erkenntnis, keine grundsaetzliche Technologie-Absage.

## Konsequenz fuer die naechste Architekturentscheidung

Die ehrlichste und wahrscheinlich produktnaeheste Schlussfolgerung ist:

### Zielbild fuer PostPilot

- **Single-agent first**
- **Retrieval only when needed**
- **Coach as behavior, not always as separate agent**
- **Subagents only for real escalation paths**

Anders formuliert:

1. direkter Hauptagent als Standard
2. kurzer technischer Fast-Path fuer einfache Grundlagenfragen
3. gezielte Dokumentensuche nur bei Quellen-, Auftrags- oder Pruefungsbezug
4. didaktisches Umlenken als Prompt-/Policy-Verhalten
5. Experten nur dort, wo sie echten Mehrwert bringen

## Harte Zusammenfassung in einem Satz

PostPilot ist im Moment fuer seinen Hauptnutzen zu schwer gebaut:

**zu viel Orchestrierung, zu viel Kontext, zu viele Tokens, zu wenig Produktgeschwindigkeit.**

## Positiver Gegenwert dieser zwei Tage

Trotz aller Ernuechterung ist die Erkenntnis sehr wertvoll.

Die letzten zwei Tage haben nicht nur "Code produziert", sondern eine wichtige Produkthypothese getestet:

> Ist Multi-Agent-Orchestrierung der richtige Default fuer PostPilot?

Die Antwort scheint aktuell klar zu sein:

> Wahrscheinlich nein.

Und genau das ist eine starke, belastbare Projekt-Erkenntnis.

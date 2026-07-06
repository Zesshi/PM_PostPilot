This document describes our approach how we retreive BA Unterrichtsunterlagen (Laufwerk L:\ Inhalte) (The teaching materials, Data)

Ja, genau. So ist die sauberere Architektur:

```text
Agent
  -> nutzt Skill / Expertenfaehigkeit
      -> nutzt Tool
          -> greift auf Datenquelle zu
```

Für PostPilot würde ich es so schneiden:

```text
study-orchestrator
  -> study-expert-theory
      -> Azure AI Search / Foundry IQ Tool
          -> Index aus PPTX-Unterlagen von Azure Files

study-orchestrator
  -> study-expert-assignments
      -> Azure AI Search / Foundry IQ Tool
          -> Index aus DOCX-Auftraegen von Azure Files
```

Der wichtige Punkt: **Der Skill ist nicht der Datenzugriff selbst.**  
Der Skill beschreibt, **wie** der Experte arbeiten soll: Quellenpflicht, keine Halluzinationen, keine direkten Lösungen, Ausgabeformat, didaktische Regeln. Das Tool macht dann den eigentlichen Zugriff: Suche, Retrieval, Zitieren, Filtern.

Microsoft beschreibt das ähnlich: **Tools** sind einzelne Aktionen wie suchen oder Daten abfragen; **Skills** sind wiederverwendbare Pakete aus Anweisungen, Ressourcen und Expertise. Sie sind komplementär, nicht entweder/oder. Siehe [Adding Skills](https://learn.microsoft.com/en-us/agent-framework/journey/adding-skills) und [Tools Overview](https://learn.microsoft.com/en-us/agent-framework/agents/tools/).

Für eure konkrete Azure-Files-Situation:

1. Azure Files SMB Share bleibt die Rohdatenquelle.
2. Azure AI Search indexiert die PPTX/DOCX-Dateien über den Azure Files Indexer: [Azure Files Indexer](https://learn.microsoft.com/en-us/azure/search/search-file-storage-integration).
3. Die Experten bekommen ein Retrieval-Tool, z.B. Azure AI Search Tool oder Foundry IQ Knowledge Base.
4. Die Expert-Skills/Prompts zwingen den Agenten, dieses Tool zu benutzen und bei fehlenden Quellen `INFO_NOT_FOUND` zu melden.

Meine Empfehlung:

- **Kurzfristig implementieren:** Tool-Anbindung an `study-expert-theory` und `study-expert-assignments`.
- **Architektonisch benennen:** Diese beiden Experten sind eure Skills/Capabilities.
- **Später sauber paketieren:** Als echte Agent Skills mit Prompt, Regeln, evtl. Ressourcen und Tool-Policy.

Also dein Satz stimmt, mit einer kleinen Präzisierung:

```text
Orchestrator-Agent
  -> ruft Experten-Skill/Experten-Agent auf
      -> Experte nutzt Retrieval-Tool
          -> Tool fragt Azure AI Search / Foundry IQ ab
              -> Search Index basiert auf Azure Files
```

Für PostPilot ist das didaktisch auch genau richtig: Der Agent “weiss” nicht frei aus dem SMB Share, sondern fragt eine zitierfähige Wissensschicht ab.

# Data ingestion pipeline

## Azure AI Search (AZ resource)

Create this resource,
under "imprt data", connect the azure file share and

- select RAG as the method for ingestion
- Parsing mode: Default
- configure RBAC Access via Managed Identity, if you have time

Dann:

- Vectorize images: nicht anhaken
- Extract text from images: nicht anhaken

- Enable semantic ranker: anhaken lassen

  > Das ist gut für RAG, weil nicht nur reine Keyword-Treffer, sondern semantisch passendere Stellen höher gerankt werden.

- Schedule indexing: für den ersten Test Once lassen.

# ICT-Campus Material Retrieval

PostPilot nutzt ICT-Campus-Unterlagen ueber ein einzelnes optionales Tool:

```text
postpilot
  -> search_ict_campus_materials
      -> Azure AI Search
          -> Index aus Azure Files SMB Share
```

Der Skill ist nicht der Datenzugriff selbst. Die Skillbeschreibung unter `assets/skills/ict-campus-materials/SKILL.md` beschreibt nur, wann und wie PostPilot das Tool verwenden soll. Das Tool in `document_retrieval.py` macht den eigentlichen Zugriff auf Azure AI Search.

## Aktueller Schnitt

- Einfache Grundlagenfragen: keine Suche, direkte Lernhilfe.
- Expliziter Quellen-, Folien-, Auftrags-, Bewertungs- oder Pruefungsbezug: `search_ict_campus_materials` direkt nutzen.
- Allgemeine Frage mit optionalem Kursbezug: zuerst allgemein helfen, danach anbieten, in den Unterlagen nachzuschauen.
- Tool-Treffer: nur zurueckgegebene Quellen zitieren.
- Kein Treffer oder Fehler: transparent sagen, keine Quelle erfinden.

## Datenkette

1. Azure Files SMB Share bleibt die Rohdatenquelle.
2. Azure AI Search indexiert PPTX- und DOCX-Dateien aus dem Share.
3. PostPilot ruft zur Laufzeit `search_ict_campus_materials` auf.
4. Das Tool gibt kompakte Treffer mit `file_name`, `source`, optional `location` und `excerpt` zurueck.

## Ingestion-Hinweise

Azure AI Search Ressource erstellen und unter "Import data" den Azure Files Share anbinden.

- RAG als Ingestion-Methode waehlen
- Parsing mode: Default
- Managed Identity/RBAC bevorzugen, API Key nur fuer MVP oder lokale Tests
- Vectorize images: aus
- Extract text from images: aus
- Semantic ranker: an
- Schedule indexing: fuer den ersten Test `Once`

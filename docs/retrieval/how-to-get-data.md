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
2. Azure AI Search indexiert alle text-extrahierbaren Kursmaterialien aus dem Share, insbesondere PPTX, DOCX, PDF und SQL/Textdateien.
3. PostPilot ruft zur Laufzeit `search_ict_campus_materials` auf.
4. Das Tool gibt kompakte Treffer mit `file_name`, `source`, optional `location` und `excerpt` zurueck.
5. Das Tool sucht bei konkreten Dateinamen zuerst gezielt in `title` und `storage_path`; ansonsten nutzt es eine groessere Kandidatenmenge und gibt nur die besten Treffer an den Agenten weiter.
6. Fuer fokussierte Suchfragen kann das Tool Semantic Captions als kurze Auszuege zurueckgeben. Fuer breite Zusammenfassungen bleibt es bei vollstaendigen Chunks.

## Ingestion-Hinweise

Azure AI Search Ressource erstellen und unter "Import data" den Azure Files Share anbinden.

- RAG als Ingestion-Methode waehlen, wenn ein Embedding-Deployment fuer Text-Vektorisierung vorhanden ist
- Parsing mode: Default
- Managed Identity/RBAC bevorzugen, API Key nur fuer MVP oder lokale Tests
- Vectorize images: aus
- Extract text from images: aus
- Semantic ranker: an
- `title`, `chunk` und wenn moeglich `storage_path` als retrievable konfigurieren
- Schedule indexing: fuer den ersten Test `Once`

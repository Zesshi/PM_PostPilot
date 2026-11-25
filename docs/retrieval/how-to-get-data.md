# ICT-Campus Material Retrieval

PostPilot nutzt ICT-Campus-Unterlagen ueber einen optionalen Kurskontext:

```text
postpilot
  -> CourseMaterialContext
      -> Azure AI Search
          -> Index aus Azure Files SMB Share
```

Die [Material-Policy](../../assets/skills/ict-campus-materials/SKILL.md) beschreibt, wie PostPilot die bereitgestellten Quellen verwendet. Der [Kurskontext](../../course_context.py) plant die Suche; [document_retrieval.py](../../document_retrieval.py) fragt den Index ab.

## Aktueller Schnitt

- Einfache Grundlagenfragen: keine Suche, direkte Lernhilfe.
- Expliziter Quellen-, Folien-, Auftrags-, Bewertungs- oder Pruefungsbezug: passende Quellen vor der Antwort abrufen.
- Allgemeine Frage mit optionalem Kursbezug: zuerst allgemein helfen, danach anbieten, in den Unterlagen nachzuschauen.
- Suchtreffer: nur zurueckgegebene Quellen zitieren.
- Kein Treffer oder Fehler: transparent sagen, keine Quelle erfinden.

## Datenkette

1. Azure Files SMB Share bleibt die Rohdatenquelle.
2. Azure AI Search indexiert alle text-extrahierbaren Kursmaterialien aus dem Share, insbesondere PPTX, DOCX, PDF und SQL/Textdateien.
3. Der Kurskontext ruft bei Bedarf `search_learning_materials` auf.
4. Die Suche gibt kompakte Treffer mit `file_name`, `source`, optional `location` und `excerpt` zurueck.
5. Bei konkreten Dateinamen sucht sie zuerst gezielt in `title` und `storage_path`; ansonsten nutzt sie eine groessere Kandidatenmenge.
6. Der Kurskontext uebergibt nur begrenzte Auszuege und Quellenangaben, keine Suchdiagnostik.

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

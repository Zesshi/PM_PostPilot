# Azure AI Search Indexing Setup fuer BA-Unterlagen

Diese Notiz dokumentiert die Azure-Portal-Konfiguration, mit der die BA-Unterrichtsunterlagen fuer PostPilot in Azure AI Search indexiert werden.

## Ziel

PostPilot soll Unterrichtsmaterialien nicht direkt aus dem Storage durchsuchen, sondern ueber eine suchbare RAG-Schicht:

```text
Storage mit BA-Unterlagen
  -> Azure AI Search Indexer
      -> Azure AI Search Index
          -> PostPilot Retrieval Tool
              -> postpilot / search_ict_campus_materials
```

PostPilot verwendet einen Agenten mit einer appseitigen Materialsuche vor der Antwort:

- Agent: `postpilot`
- Kontextanbieter: `search_ict_campus_materials` in `course_context.py` (kein natives Modell-Tool)

Da PPTX- und DOCX-Dateien in der Praxis oft im selben Themenordner liegen, verwenden wir einen gemeinsamen Index und filtern zur Laufzeit ueber Dateiname, Pfad oder Content-Type.

## Azure AI Search

Search Service:

```text
dev-postpilot-search-service01
```

Empfohlener Import-Flow fuer den aktuellen RAG-Index:

```text
Import data -> RAG / vectorized text search
```

Der aktuelle PostPilot-Code verwendet standardmaessig Azure-AI-Search-Textsuche mit Semantic Ranking. Wenn im Index ein funktionierendes Vektorfeld mit Query-Vectorizer vorhanden ist, kann zusaetzlich Hybrid Search aktiviert werden.

Beim RAG-Wizard muss ein Embedding-Deployment fuer Text-Vektorisierung konfiguriert sein. Der Wizard erzeugt automatisch ein Feld wie `text_vector`. Dieses Vektorfeld muss gemaess Microsoft-Doku Dimensionen und ein Vector-Search-Profil haben. Wenn der Wizard kein passendes Embedding-Modell/Dims verdrahtet, bricht die Indexerstellung mit Fehlern wie diesem ab:

```text
InvalidField: The vector field 'text_vector' must have the property 'dimensions' set.
```

`Multimodal RAG` ist fuer den MVP ebenfalls nicht noetig, solange die wichtigsten Inhalte als normaler Text in DOCX/PPTX vorliegen.

## Datenquelle

Im Portal wurde im RAG-Import die Azure Data Lake Storage Gen2 / Blob-Quelle konfiguriert:

```text
Subscription:    sub-ai-track-vetschjo-01
Storage account: devstudyagentstoacc01
Blob container: dev-container-all-ba-material
Blob folder:    BA_Unterlagen
```

Hinweis: Auch wenn fachlich von Azure Files / SMB Share gesprochen wird, ist fuer diesen Import-Flow entscheidend, wo die Dateien fuer Azure AI Search erreichbar liegen. Im aktuellen Portal-Setup ist das ein Blob/ADLS-Container.

## Parsing

Parsing-Konfiguration:

```text
Parsing mode: Default
```

Default ist fuer den MVP passend, weil Azure AI Search Office-Dokumente wie DOCX und PPTX selbst extrahieren kann.

Nicht aktiviert:

```text
Enable document layout detection: off
Enable deletion tracking: off fuer MVP
```

Managed Identity:

```text
Authenticate using managed identity: optional
```

Fuer Produktion bevorzugt Managed Identity + RBAC. Fuer den ersten MVP kann die Portal-Verbindung einfacher sein.

## RAG- und Image-Optionen

Wenn im Portal trotzdem der RAG-Wizard verwendet wird, dann muss in `Vectorize your text` ein Embedding-Modell ausgewaehlt werden, z.B. `text-embedding-3-small`. Das erzeugte Vektorfeld braucht dann passende Dimensionen:

```text
text-embedding-3-small: 1536
text-embedding-3-large: 3072
```

Wichtig: Wenn das Embedding-Modell im Microsoft Foundry-Projekt deployt wurde, im Wizard bei `Vectorize your text` **Microsoft Foundry** als Provider auswaehlen, nicht `Azure OpenAI`.

Sonst findet der Wizard unter Umstaenden kein Embedding-Modell in der Subscription und erzeugt spaeter ein kaputtes oder unvollstaendiges `text_vector`-Feld. Typischer Folgefehler:

```text
InvalidField: The vector field 'text_vector' must have the property 'dimensions' set.
```

Wenn kein funktionierendes Vektorfeld benoetigt wird, kann PostPilot weiterhin ohne Hybrid Search laufen. Dann `POSTPILOT_SEARCH_RETRIEVAL_MODE=semantic` verwenden.

Image-Optionen nicht aktivieren:

```text
Vectorize images: off
Extract text from images: off
```

Diese Optionen erst aktivieren, wenn wichtige Inhalte nur als Screenshots, Diagramme oder Bilder in den Unterlagen vorkommen.

## Ranking und Indexing Schedule

Aktiviert:

```text
Enable semantic ranker: on
```

Das ist fuer RAG sinnvoll, weil Suchtreffer semantisch besser gerankt werden als bei reiner Keyword-Suche.

Schedule fuer den ersten Test:

```text
Schedule indexing: Once
```

Nach erfolgreichem Test kann ein regelmaessiger Schedule konfiguriert werden, z.B. taeglich oder stuendlich. Hier kommt es wirklich drauf an, ob die Daten inkrementell dazukommen (hochgeladen werden von den Coaches), oder ob wir bereits von Anfang an das ganze BA-Jahr einlsesen dürfen (deutlich effizienter und einfacher)

## Field Definitions

Die automatisch erzeugten Basisfelder sollen fuer den MVP ungefaehr so aussehen:

```text
<auto generated>       -> chunk_id     Edm.String
<auto generated>       -> parent_id    Edm.String
content                -> chunk        Edm.String
metadata_storage_name  -> title        Edm.String
```

Zusaetzlich wurden diese Felder hinzugefuegt:

```text
metadata_content_type  -> content_type  Edm.String
metadata_storage_path  -> storage_path  Edm.String
```

`storage_path` ist wichtig fuer Quellenangaben und konkrete Dateinamensuchen. `content_type` kann spaeter helfen, Dateitypen robuster auseinanderzuhalten.

Falls im Portal verfuegbar, fuer `content_type` und `storage_path` aktivieren:

```text
Retrievable: on
Searchable:  on
Filterable:  optional
```

Im produktiven Index `rag-1783342682957` waren `content_type` und `storage_path` bereits `Searchable`, aber nicht `Retrievable` und nicht `Filterable`. Das reicht fuer konkrete Dateinamensuchen, aber nicht fuer saubere Quellenpfade in Antworten. `Retrievable` kann nachtraeglich aktiviert werden. Fuer `Filterable` braucht es bei bestehenden Feldern normalerweise einen Index-Rebuild oder neue Felder.

## Empfohlener Indexname

Fuer den gemeinsamen Index:

```text
postpilot-learning-materials
```

Der Index enthaelt gemischte Theorie- und Auftragsunterlagen. Die Trennung passiert zur Laufzeit im Retrieval Tool ueber Metadaten wie:

```text
title
storage_path
content_type
```

## PostPilot Env-Konfiguration

Passende Runtime-Konfiguration fuer `.env` bzw. Hosted-Agent-Environment:

```env
POSTPILOT_SEARCH_ENDPOINT=https://dev-postpilot-search-service01.search.windows.net
POSTPILOT_SEARCH_INDEX_NAME=postpilot-learning-materials

POSTPILOT_SEARCH_CONTENT_FIELD=chunk
POSTPILOT_SEARCH_TITLE_FIELD=title
POSTPILOT_SEARCH_SOURCE_FIELD=storage_path
POSTPILOT_SEARCH_CONTENT_TYPE_FIELD=content_type
POSTPILOT_SEARCH_FILTER_MODE=none
POSTPILOT_SEARCH_USE_SELECT=true
POSTPILOT_SEARCH_CANDIDATE_TOP=50
POSTPILOT_SEARCH_MAX_RESULT_TOP=5
POSTPILOT_SEARCH_RETRIEVAL_MODE=semantic
POSTPILOT_SEARCH_SEMANTIC_CONFIGURATION_NAME=<semantic-config-name>
POSTPILOT_SEARCH_EXCERPT_MODE=auto
POSTPILOT_SEARCH_CAPTION_HIGHLIGHT_ENABLED=false
POSTPILOT_SEARCH_VECTOR_FIELD=text_vector
POSTPILOT_SEARCH_VECTOR_K=50
POSTPILOT_SEARCH_FILENAME_SEARCH_ENABLED=true

# Optional fuer MVP/lokale Tests mit Search Query Key.
# Fuer Produktion besser Managed Identity + RBAC verwenden.
# POSTPILOT_SEARCH_API_KEY=<query-or-admin-key>

# Optional, falls content_type oder eine neue file_extension im Index filterable ist:
# POSTPILOT_SEARCH_FILTER_MODE=content_type
```

Wenn die Rohdaten weiterhin als Azure Files Share benannt werden sollen:

```env
POSTPILOT_AZURE_FILES_SHARE_NAME=<name-des-file-shares-oder-material-stores>
```

Diese Variable ist fuer PostPilot vor allem Dokumentation/Diagnose. Die Runtime-Abfrage geht ueber Azure AI Search.

## Test nach dem Indexing

Im Azure AI Search Service:

```text
Search explorer
```

Testbegriffe aus den Unterlagen suchen, z.B.:

```json
{
  "search": "Router"
}
```

Erwartung:

- Treffer enthalten `chunk` mit Dokumenttext
- Treffer enthalten `title`
- Treffer enthalten `storage_path`
- idealerweise ist ueber `title`, `storage_path` oder `content_type` erkennbar, ob es eine PPTX- oder DOCX-Quelle ist

## Anschluss an PostPilot

Im aktuellen Code ist genau ein Retrieval-Kontextanbieter verbunden:

```text
postpilot                 -> search_ict_campus_materials
```

Das Tool nutzt den gemeinsamen Azure AI Search Index. Der Scope wird zur Laufzeit gefiltert:

```text
search_ict_campus_materials -> storage_path enthaelt pptx, ppt, docx oder doc
```

Fuer lokale Tests:

```powershell
Copy-Item .env.example .env
```

Dann in `.env` mindestens setzen:

```env
FOUNDRY_PROJECT_ENDPOINT=<foundry-project-endpoint>
AZURE_AI_MODEL_DEPLOYMENT_NAME=<chat-model-deployment>
POSTPILOT_SEARCH_ENDPOINT=https://dev-postpilot-search-service01.search.windows.net
POSTPILOT_SEARCH_INDEX_NAME=postpilot-learning-materials
POSTPILOT_SEARCH_SOURCE_FIELD=storage_path
POSTPILOT_SEARCH_FILTER_MODE=none
POSTPILOT_SEARCH_SEMANTIC_CONFIGURATION_NAME=<semantic-config-name>
```

Authentifizierung gegen Azure AI Search:

```text
Option A, MVP/lokal:
POSTPILOT_SEARCH_API_KEY=<query-key>

Option B, Produktion:
Kein API Key. Stattdessen Managed Identity oder lokaler User mit Search Index Data Reader auf dem Search Service.
```

Wenn `POSTPILOT_SEARCH_API_KEY` gesetzt ist, nutzt PostPilot diesen Key. Sonst nutzt PostPilot `DefaultAzureCredential`.

### Troubleshooting: API Key passt nicht

Fehlerbild:

```text
The given API key doesn't match service's internal, primary or secondary keys.
```

Typische Ursachen:

- Der Key stammt nicht vom Search Service `dev-postpilot-search-service01`.
- Es wurde versehentlich ein Foundry-/Azure-OpenAI-Key statt eines Azure-AI-Search-Keys eingetragen.
- `POSTPILOT_SEARCH_ENDPOINT` zeigt auf einen anderen Search Service als der Key.
- In der Hosted-Agent-Umgebung wurde ein Platzhalter oder alter Wert fuer `POSTPILOT_SEARCH_API_KEY` deployt.

Fix fuer MVP/lokal:

1. Azure Portal -> Azure AI Search Service -> `Keys`.
2. Einen Query Key oder Admin Key von genau diesem Search Service kopieren.
3. In `.env` bzw. Agent Environment setzen:

```env
POSTPILOT_SEARCH_ENDPOINT=https://dev-postpilot-search-service01.search.windows.net
POSTPILOT_SEARCH_API_KEY=<key-von-dev-postpilot-search-service01>
```

Fix fuer Produktion:

1. `POSTPILOT_SEARCH_API_KEY` entfernen oder leer lassen.
2. Dem Hosted Agent bzw. seiner Managed Identity auf dem Search Service die Rolle `Search Index Data Reader` geben.
3. PostPilot nutzt dann `DefaultAzureCredential` statt API Key.

## Offener Punkt

Der aktuelle MVP nutzt einen gemeinsamen Index. Falls PostPilot spaeter strenger zwischen Theorie und Arbeitsauftraegen unterscheiden soll, gibt es zwei saubere Optionen:

1. Runtime-Filter ueber Dateiendung oder `content_type`
2. Eigene Ingestion, die ein Feld `document_type` schreibt:

```text
document_type = theory
document_type = assignment
```

Die zweite Variante ist langfristig robuster, aber fuer den MVP nicht zwingend noetig.

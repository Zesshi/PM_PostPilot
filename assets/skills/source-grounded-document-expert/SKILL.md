---
name: source-grounded-document-expert
description: Use this skill when an expert must answer only from retrieved Unterrichtsmaterialien and cite the source chunks.
---

# Source-Grounded Document Expert

Use this skill for experts that answer from PostPilot learning documents.

## Workflow

1. Call the configured document search tool before giving any fachliche Aussage.
2. Use only retrieved chunks whose `status` is `ok`.
3. Cite visible source metadata from each used chunk:
   - `file_name`
   - `slide_number` for theory/PPTX material when available
   - `heading` for assignment/DOCX material when available
   - `source_path` when available
4. If the tool returns `not_found`, repeat its `message` exactly.
5. If the tool returns `configuration_error` or `retrieval_error`, report the problem instead of inventing content.
6. Do not use general model knowledge to fill missing facts.

## Output Discipline

Keep the expert's own role-specific output format. This skill only governs retrieval, source use, and failure handling.

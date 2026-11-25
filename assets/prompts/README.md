# Prompt Storage

The system prompt is intentionally stored in a file rather than hard-coded in Python.

Reasons:

- Better version control in Git.
- Easier reviews of prompt changes.
- Clear separation between code and behavior.
- Prompt changes can be reviewed without changing Python code.

## Conventions

- Filename: `postpilot.system.md`
- Encoding: UTF-8
- Content: only the agent's instructions.
- Instruction language: English for the system prompt, material policy, and tool descriptions.
- Response language: match the student's current question (English or German); explicit language requests take priority. Use informal "du" in German. For ambiguous messages, use conversation context, then German as a fallback.
- Quotations and citations: retain original-language verbatim quotes and source labels; write surrounding explanations in the response language. Retrieved German text must not force an English answer into German.
- Retrieval language: use the course materials' terminology and preserve relevant German terms and filenames.
- Simple answers: core point first, normally 1-3 short sentences and at most 60 words including an optional follow-up offer. Expand when requested or necessary for accuracy or understanding.
- Clarification: ask one focused question and wait when missing context would change the answer; do not interrogate students about clear concept questions.
- Visuals: use small labeled plain-text diagrams for flows and relationships when helpful. This runtime has no configured image renderer.
- Activities: demos and numbered checklists are chat-driven, not clickable UI controls. Track updates only within the visible conversation.

English instructions are a maintainability choice, not a guarantee of better model behavior.
The coaching boundary applies regardless of response language. Validate behavior on the
target model using the [coaching regressions](../../docs/testing/testing-suite-jonas.md#coaching-regressionen).

## Active instruction files

- [System prompt](postpilot.system.md).
- [Material policy](../skills/ict-campus-materials/SKILL.md).
- [Exam preparation](../skills/exam-preparation/SKILL.md).
- [Usage boundaries](../skills/usage-boundaries/SKILL.md), also mandatory during exam feedback.

The runtime combines the system prompt and all three skills in [`build_instructions`](../../main.py).
As with the existing material policy, skill text is loaded at startup, not discovered
automatically by Foundry or VS Code. Its trigger rules determine when the agent follows
the exam workflow; ordinary concept questions do not require exam setup.
Changes take effect after a restart locally or a redeployment of the hosted agent.

Exam preparation supports numbered modules and standalone courses using indexed
materials. Module descriptions and objectives come from the indexed folder
`000 Modulbeschrieb`; supporting theory comes from local course materials.
Explained answers are permitted only after an attempt or explicit skip of a specific
original question the agent generated earlier in the current conversation.
Existing assignments, real exams, and retrieved solutions remain protected.

## Reading the system prompt in Python

```python
from pathlib import Path

prompt_path = Path("assets/prompts/postpilot.system.md")
instructions = prompt_path.read_text(encoding="utf-8").strip()
```

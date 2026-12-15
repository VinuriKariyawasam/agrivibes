# Extension Design — AgriVibe

## Overview

This project extends the original AgriVibe agricultural advisory
assistant with two selected cases:

- Case 5: Ask First
- Case 7: Language Layer — Sinhala

The existing multi-agent architecture, agricultural knowledge
retrieval, FieldSat integration and safety guardrails are retained.

## Case 5 — Ask First

### Problem

Farmers may ask incomplete questions such as "Should I spray?"
Providing agricultural recommendations without knowing the field
or problem can lead to inappropriate advice.

### Design

An AskFirstMiddleware component is integrated into the orchestrator
before specialist execution.

A structured LLM assessment classifies requests into knowledge,
field-state, decision or other requests.

| Request type | Required information |
|---|---|
| Knowledge | No mandatory field or problem |
| Field-state | Field |
| Decision | Field and specific problem or purpose |
| Other | No agricultural clarification requirement |

Routine cultivation schedule questions are treated as knowledge
questions. Decisions based on current field or weather conditions
still require the relevant information.

When information is missing, the middleware returns one short
clarification question with status needs_clarification.

Specialists are not executed during clarification.

The pending request and clarification count are maintained in
the conversation state. The maximum number of consecutive
clarification questions is two.

If information remains insufficient, the system returns a safe
response instead of inventing agricultural advice.

Previously saved field information is retrieved from the farmer
store to avoid unnecessary repeated questions.

### Implementation

- backend/src/agrivibe/agents/orchestrator/clarification.py
- backend/src/agrivibe/agents/orchestrator/memory.py
- backend/src/agrivibe/agents/orchestrator/agent.py
- backend/src/agrivibe/agents/orchestrator/prompts.py
- backend/src/agrivibe/models/chat.py

### Alternatives considered

Keyword-only classification would be cheaper but less flexible
for natural-language requests.

A separate clarification agent would introduce additional
architectural complexity.

Middleware was selected to enforce clarification before the
existing specialist workflow without replacing that workflow.

### Trade-offs and limitations

Structured LLM classification supports flexible requests but
adds latency and model usage.

Classification can occasionally be incorrect for ambiguous
requests.

Conversation and farmer memory are in-memory and are lost when
the backend process is restarted.

## Case 7 — Language Layer

### Problem

Sinhala-speaking farmers should be able to use the same
agricultural advisory workflow without having to ask in English.

### Design

Language detection is performed for every incoming message.

Messages containing Sinhala characters are classified as Sinhala.
Other messages default to English.

Sinhala input is translated into English before the orchestrator
processes the request. The final answer or clarification is
translated back into Sinhala.

The same existing specialist agents are used for both languages.

An editable glossary contains agricultural terminology.

Numbers and registered field IDs are extracted and compared
between the original and translated text.

If output translation fails validation, the original English
answer is returned with an explanatory note.

If input translation cannot be verified, the request is stopped
before specialist execution.

Sinhala input is moderated and personal phone information is
redacted before translation.

### Implementation

- backend/src/agrivibe/core/language.py
- backend/src/agrivibe/core/farm_glossary.json
- backend/src/agrivibe/service/chatting.py
- backend/src/agrivibe/dependencies.py
- backend/src/agrivibe/models/chat.py

### Alternatives considered

Separate Sinhala specialist agents would duplicate agricultural
prompts and increase maintenance requirements.

A separate external translation service would introduce another
service dependency.

A shared translation layer was selected to preserve the existing
English specialist workflow.

### Trade-offs and limitations

Translation introduces additional model calls and latency.

Number and field-ID validation does not guarantee complete
semantic equivalence or correct association of every number
with its unit.

Romanized Sinhala (Singlish) is not reliably detected.

## Safety integration

Existing moderation, personal information redaction, tool limits,
tool-output protection and agricultural dose checks are retained.

Both extensions are covered by automated tests and golden
evaluation scenarios.

The original evaluation gate thresholds remain unchanged.

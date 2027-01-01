---
name: ai-threats
description: Identify OWASP LLM and agentic threats (direct and planted-text injection); open the full entry before using any LLM/ASI label.
---

# AI threats (OWASP LLM and agentic)

Apply this skill to chunks whose map or code involves an LLM, agent, RAG,
tool use, or model-mediated action. Load `ground-rules` first; this skill
does not replace it.

## Step 1 — Decide the attacker kind

- `outsider`: an external or unauthenticated actor reaches the model through
  a public entry point.
- `logged_in_user`: an authenticated user acts directly through their own
  session.
- `planted_text`: instructions are planted in data the model later reads
  (RAG passage, document, email, issue title, tool output, memory row), so
  the model itself carries the payload to its context.

## Step 2 — Classify direct vs planted-text injection

**Direct injection:** the user (or attacker with the user's access path)
supplies input that changes model behavior. The payload travels from the
user to the model in the same turn. Open `resources/owasp-llm/full/LLM01.md`
and confirm the mechanism before labeling `LLM01` (prompt injection).

**Planted-text injection:** the attacker places text somewhere the model
ingests later without the user supplying it in that turn. The same input can
be direct for one session and planted for another. Ask: where does the text
get stored, and which later read brings it into the model context? If you
cannot name both the planting point and the reading point, record an
unknown and keep confidence `Low`.

## Step 3 — Pick OWASP LLM and agentic labels

Open `resources/owasp-llm/cards.md` to list `LLM01`–`LLM10`, then open
`resources/owasp-llm/full/<id>.md` and check the definition matches the
mechanism shown in code before using the label. Cards are reminders, not
proof.

Common mappings:
- Payload changes model behavior → `LLM01` Prompt Injection.
- Model leaks protected data through output → `LLM02` Sensitive Information
  Disclosure.
- Model output reaches a privileged action → `LLM03` Excessive Agency.
- Training data, model, or pipeline tampered → `LLM04` Supply Chain or
  `LLM05` Data and Model Poisoning.

Open `resources/owasp-agentic/cards.md` to list `ASI01`–`ASI10`, then open
`resources/owasp-agentic/full/<id>.md` and check the definition matches
before using the label.

Common mappings:
- Agent's goals or decision pathways redirected → `ASI01` Agent Goal Hijack.
- Legitimate tool used unsafely → `ASI02` Tool Misuse and Exploitation.
- Credentials or role inherited to escalate → `ASI03` Identity and
  Privilege Abuse.
- Stored memory or context corrupted → `ASI06` Memory & Context Poisoning.

Never use a label you have not opened and matched. If no full entry exists
for a label, do not use it.

## Step 4 — Ground each threat

Every AI threat needs a real `map_path` (each adjacent pair linked by a
Phase 1 relationship) and `code_evidence` at the cited `file`/`lines`.
If the model call, tool call, or data store cannot be cited, do not write
the threat; record the gap as unknown with `Low` confidence.

## Checks

- [] The attacker value matches who controls the entry point.
- [ ] For planted text, both the planting point and the model read point are
      named and cited.
- [ ] Every `owasp_llm` / `owasp_agentic` label has a full entry opened and
      matched to the code.
- [ ] No label chosen from memory or card text alone.
- [ ] Every claim has a real map ID and code evidence; no invention.

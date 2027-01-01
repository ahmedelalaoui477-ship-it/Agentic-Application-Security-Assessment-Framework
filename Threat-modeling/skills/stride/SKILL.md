---
name: stride
description: Apply STRIDE to every element in a chunk, using the resources cards and opening the full entry before using a label.
---

# STRIDE in a chunk

## Steps

1. Open `resources/stride/cards.md` and list the six categories exactly.
2. For each element in the chunk map (`EP-`, `CMP-`, `DF-`, `TB-`, `SC-`, `SNK-`), ask the applicable questions:
   - **Spoofing**: can identity or source be faked?
   - **Tampering**: can data, code, or configuration be changed?
   - **Repudiation**: can an action be denied without evidence?
   - **Information disclosure**: can protected data be read?
   - **Denial of service**: can availability be reduced?
   - **Elevation of privilege**: can authority be gained?
3. Focus by element: `EP-` input/auth, `CMP-` state/operations, `DF-` transit, `TB-` crossings, `SC-` bypass/disable, `SNK-` dangerous operations.
4. Before using a STRIDE label, open `resources/stride/full/<label>.md` and check the definition matches. Before using any other framework label, open its full entry under `resources/<framework>/full/<id>.md` and check it matches. Cards are reminders, not proof.
5. Keep a threat only when it has a real map path and code evidence. If evidence is missing, record unknown/Low confidence instead of inventing.
6. Write `labels.stride` with exact category names from the cards. Add CWE/OWASP/ATLAS labels only after opening and matching their full entry.
7. A control never deletes the threat; list it and explain what it does and does not stop.
8. Quote all free-text YAML values (including reviewer `problem`, `searched`, and `suggested_fix`) as double-quoted YAML strings; never leave free text bare, because an unquoted colon, leading `- `, `#`, bracket, or quote inside the text breaks YAML parsing.
9. Return all stage data in one fenced ```yaml block; the runner parses only that block (the last one if several) and never guesses YAML from prose.

## Example — made-up app “RecipeBox” (not dvla)

**Good:** Map path `EP-02 -> CMP-02 -> DF-03 -> SNK-02`; evidence `recipes.py:42-45` shows `title` from `request.form` concatenated into SQL. Threat: “Recipe title reaches SQL execution without parameter binding.” Label `tampering`, CWE-89. Every claim has a real map ID and code lines.

**Bad:** “RecipeBox surely leaks admin passwords through Redis because it looks like a chat app.” No map IDs, no code lines, labels chosen from memory, and a control (“login required”) used to delete the SQL finding. Reject it and record the gap as unknown instead.

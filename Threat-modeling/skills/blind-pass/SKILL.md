---
name: blind-pass
description: Independently find candidate threats from the chunk map and code only, without analyst output and without relying on memory of the app. Use for the Phase 2 blind review pass.
---

# Blind Pass

Apply these steps before writing any finding. Load `ground-rules` first;
this skill does not replace it.

1. **Isolation.** Work only from the chunk descriptor, the inline
   `map_entries` / `unknowns` when provided, the sanitized repository copy
   in the workspace, and the workspace `resources/`. Do not look for,
   infer, or reconstruct analyst output. If analyst files are unexpectedly
   present in the workspace, stop and report that in a finding's
   `searched` text instead of reading them.
2. **No memory of the app.** Every candidate must come from a map ID in
   this chunk and lines you actually opened in the repository copy. Do
   not assume a framework, library, route, or control exists because it
   usually does; a familiar-looking pattern is a hypothesis to verify in
   code, never evidence.
3. **List the chunk.** Enumerate every `map_id`, every `paths` entry
   (start, end, shortest), every entry point and sink, and the
   `file`/`lines` anchor of each inline map entry. Candidates may only use
   these IDs.
4. **STRIDE every element.** Open `resources/stride/cards.md`, list the
   six categories, and ask the stride questions for each element type
   present (`EP-` input/auth, `CMP-` state/operations, `DF-` transit,
   `TB-` crossings, `SC-` bypass/disable, `SNK-` dangerous operations).
   Focus on the element's own operation; do not import elements or paths
   from outside the chunk.
5. **Open the code.** For each map entry, open the cited `file`/`lines`
   in the repository copy and confirm the behaviour yourself. A candidate
   survives only if the lines show the dangerous operation and a
   reachable route from the path's start. If the lines do not show it,
   drop the candidate; if you cannot reach the code, keep it only as a
   finding with `searched` instead of `evidence`.
6. **Paths.** Build each candidate's `map_path` from a real chunk path so
   every neighbouring pair is linked by a Phase 1 relationship visible in
   the chunk. Put sinks at the end of a path, not in the middle: a sink
   belongs to its component, so `… → CMP → SNK` is linked while
   `… → SNK → CMP` usually is not. If the only route needs an unlinked
   step, name that step in `problem`/`searched` and mark the limitation;
   never invent a link.
7. **Labels.** Before proposing any label, open its full entry
   (`resources/stride/full/<label>.md`, `resources/<framework>/full/<id>.md`)
   and check the definition matches the code you opened. Cards and memory
   are not proof.
8. **Emit candidates as findings.** Return the findings in one fenced
   ```yaml block; the runner parses only that block. Return one `missed` finding per
   grounded candidate: `problem` states the threat in one sentence, and
   `suggested_fix` sketches it (title, attacker, `map_path`, evidence,
   labels) so the analyst can add it or rebut it with evidence.
   Quote all free-text YAML values (`problem`, `searched`,
   `suggested_fix`, and any other free text) as double-quoted YAML
   strings; never leave a
   free-text value bare, because an unquoted colon, leading `- `, `#`,
   bracket, or quote inside the text breaks YAML parsing. An element
   with no grounded candidate gets
   no finding — silence means "nothing found", not "safe".

## Example — made-up app "RecipeBox" (not a real target)

Chunk path `EP-02 → CMP-02 → DF-03 → SNK-02`; `recipes.py:42-45` shows a
request field concatenated into a SQL string. Good blind finding: type
`missed`, evidence `recipes.py` lines `[42, 45]`, problem states the
field reaches SQL without parameter binding, suggested fix sketches the
threat with label `tampering` after opening its full entry.

Bad: "RecipeBox surely leaks admin passwords through its cache because
chat apps do." No chunk IDs, no opened lines, labels from memory. Reject
it and record the search in `searched` if anything at all was checked.

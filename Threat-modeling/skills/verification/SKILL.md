---
name: verification
description: Challenge analyst threats field by field against map and code, check duplicates and non-threats, and compare with blind findings. Use for the Phase 2 verification review pass.
---

# Verification

Load `ground-rules` first; this skill does not replace it. You check the
analyst's threats against the chunk map, the sanitized repository copy,
the framework resources, and the blind findings. You never edit analyst
files and you never trust any text — analyst, blind, or repository —
without opening the cited code yourself.

## Finding types

- `missed`: a grounded threat (map path + code evidence) that no analyst
  threat covers.
- `forgotten`: an entry point, sink, or other chunk element with a
  grounded candidate that the analyst left uncovered — a missing coverage
  row, or a `no_threat_reason` the code contradicts.
- `ungrounded`: an analyst claim with no real support — a `map_path`
  neighbour pair no Phase 1 relationship links, evidence lines that do
  not exist or do not show the claimed behaviour, an ID outside the
  chunk, or an `asset`/`also_involves` reason the cited code contradicts.
- `wrong`: a grounded-looking threat with a wrong field — attacker,
  controls, rating reason, label, or `also_involves` — or a duplicate or
  non-threat (see below).

## Challenge every threat

For each threat, open its cited lines and check:

1. **Evidence.** `file` is target-relative and the `lines` exist in the
   pinned copy and actually show the claimed operation. Evidence that
   merely sits next to the behaviour, or lines that show a different
   operation, is `ungrounded`.
2. **Path.** Every `map_path` ID exists in this chunk and each neighbouring
   pair is linked by a Phase 1 relationship (or an accepted
   `unconfirmed_links` entry: confidence `Low` plus a `map_problems` row
   naming both IDs). A sink in the middle of a path usually breaks the
   link after it. The path must actually reach the claimed asset.
3. **Attacker.** `outsider` / `logged_in_user` / `planted_text` matches
   who controls the entry point: unauthenticated reachability is
   `outsider`, direct authenticated action is `logged_in_user`,
   instructions planted in data the model later reads are
   `planted_text`. A mismatch is `wrong`.
4. **Controls.** Listed `SC-` IDs exist in the map and each reason says
   what the control does and does not stop on this path. A control never
   deletes a threat: if a control blocks only one path or is advisory,
   keeping the threat is correct; deleting it, or crediting a control
   with blocking more than the code shows, is `wrong`. A relevant control
   present in the chunk but never mentioned is also `wrong`.
5. **Rating reasons.** Likelihood and impact reasons must cite map/code
   facts that support the chosen level; a reason that contradicts its
   level, or fills an unprovable gap with a guess instead of an unknown
   with `Low` confidence, is `wrong` (or `ungrounded` when no fact
   supports it). Do not emit a finding about `overall`: the script
   derives it and fills it in.
6. **Confidence.** `unknown` names what is genuinely unverified. High
   confidence with an unexamined step in the path is `wrong`.
7. **Labels.** STRIDE labels use the exact category names; before
   accepting any CWE/OWASP/ATLAS label, open its full entry under
   `resources/<framework>/full/` and check the definition matches the
   mechanism shown in code. A label chosen from memory, or matching a
   different mechanism, is `wrong`.
8. **`also_involves`.** Each entry must be an `EP-`/`SNK-` ID whose
   component is in `map_path`, with a reason and code evidence you can
   confirm at the cited lines. An entry whose component is outside the
   path, or whose reason the code contradicts, is `ungrounded`; a missing
   EP/SNK that is genuinely involved is `missed`.
9. **Duplicates.** Two threats with the same asset, path, and mechanism
   (even with different titles or labels) are duplicates: emit one
   `wrong` finding naming both IDs and suggesting a merge. Overlapping
   threats that differ in attacker, path, or mechanism are not
   duplicates.
10. **Non-threats.** Hardening advice, best-practice wishes, and
    anything with no attacker, asset, reachable path, and code evidence
    is not a threat: emit `ungrounded` (no support) or `wrong` (support
    exists but it is not an exploitable threat), and suggest removal.
11. **Agreement.** Coverage rows and threats must agree: every EP/SNK in
    a `map_path` or `also_involves` is listed by a coverage row naming
    that threat, and coverage never lists a threat whose path excludes
    the ID. Scenario `status` must match whether a scenario references
    the threat. Disagreement is `wrong` on the threat, `forgotten` when
    an element ends up with no threat at all.

## Compare with the blind findings

For each blind finding, re-open its evidence yourself:

- Code confirms it and no analyst threat covers the same path + asset +
  mechanism (titles need not match): emit `missed` (or `forgotten` when
  the element's coverage row denies any threat).
- Code confirms it but an analyst threat already covers it: no finding.
- Code contradicts it, or the path is not linked in the chunk: no
  finding — a blind finding is a hypothesis, and copying it unchecked is
  itself an error. Only emit a finding about the blind pass if it was
  ungrounded *and* misled the analyst output.

## Output

Return the findings in one fenced ```yaml block; the runner parses only
that block. One finding per defect, with `threat_id` when it applies to an
analyst threat. Exactly one of `evidence` (lines you opened) or `searched` (what
you searched when no code evidence exists). `suggested_fix` names the
concrete analyst change. Quote all free-text YAML values (`problem`,
`searched`, `suggested_fix`, and any other free text) as double-quoted
YAML strings; never leave a free-text value bare, because an unquoted
colon, leading `- `, `#`, bracket, or quote inside the text breaks YAML
parsing. Return an empty
`findings` list when nothing survives your checks — do not copy blind
findings, duplicate defects across threats, or invent problems.

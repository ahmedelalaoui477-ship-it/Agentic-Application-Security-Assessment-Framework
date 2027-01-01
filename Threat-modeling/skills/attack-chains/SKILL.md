---
name: attack-chains
description: Judge candidate attack paths; for planted text show both how it gets in and how it reaches the model.
---

# Attack chains

A candidate threat is only real if there is a complete, linked path from an
entry point to a dangerous action or data exposure. Load `ground-rules` and
`ai-threats` first; this skill does not replace them.

## Step 1 — Build the candidate path

Take each `map_path` candidate and check that every neighbouring pair is
linked by a Phase 1 relationship (data flow, trust boundary crossing,
component containment, or an accepted `unconfirmed_links` entry with
confidence `Low` plus a `map_problems` row naming both IDs). A sink belongs
at the end of a path (`… → CMP → SNK`); `… → SNK → CMP` is usually not
linked.

## Step 2 — Judge reachability

For each candidate, open the cited code at every `file`/`lines` anchor and
confirm:
- the start (EP or CMP) actually accepts attacker-controlled input;
- each middle step actually passes data forward (not just declares it);
- the end (SNK or privileged component) actually performs the dangerous
  operation on that data.

If any link is only assumed, drop the candidate or keep it only as an
unknown with `Low` confidence. Never invent a link.

## Step 3 — Planted-text chains need two legs

For `attacker: planted_text`, the path must show **both** legs:

1. **How it gets in:** where the attacker plants text and how it reaches a
   store the model reads (RAG corpus, document, email, issue, memory row,
   tool output). Cite the ingestion code (write path) and the map ID of the
   store or flow.
2. **How it reaches the model:** which later read pulls the planted text
   into the model context, and how the model output then reaches an action
   or data exposure (tool call, email send, DB write, rendered output).

A planted-text threat with only leg 1 or only leg 2 is incomplete: record
the missing leg as unknown with `Low` confidence.

## Step 4 — Split or merge

If a candidate splits into two independent mechanisms (different entry point
or different sink), write two threats. If two candidates share the same
cause and path, merge them into one threat (one title, one `map_path`,
combined evidence).

## Checks

- [ ] Every neighbouring pair in `map_path` is linked in Phase 1 or an
      accepted unconfirmed link.
- [ ] Sink is at the end of the path, not in the middle.
- [ ] Every `file`/`lines` anchor exists and shows the claimed behaviour.
- [ ] Planted-text threats cite both the planting point and the model read
      point.
- [ ] No candidate survives without code evidence at each step.

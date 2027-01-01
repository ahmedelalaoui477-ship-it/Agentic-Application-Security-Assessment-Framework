---
name: scenarios
description: Write safe scenarios for High threats with preconditions, steps, success proof, failure signs, tries, and safety.
---

# Scenarios

Write one or more safe scenarios for every `High`-rated threat (status
`scenario_written`). Lower-rated threats may be `listed_only` unless a
scenario is still useful. Load `ground-rules` first; this skill does not
replace it.

## Step 1 — Scope to High threats

A scenario exercises one or more threats. Every scenario's `threat_ids`
must reference threats that exist, and every `High` threat must have at
least one scenario referencing it (status `scenario_written`).

## Step 2 — Preconditions

List conditions that must hold before the scenario starts — what the
attacker can reach, what state exists, what controls are in place. Cite
the map IDs and code lines that establish each precondition.

## Step 3 — Steps

Ordered actions, first to last. Each step is something the tester actually
does (send a request, plant text, trigger a read, invoke a tool). Steps
must follow the threat's `map_path` in order. For planted-text threats,
include both the planting step and the later read step.

## Step 4 — Success proof

Observable evidence that the threat succeeded: HTTP status and body,
returned data, a tool call made, a file written, an email sent. It must be
checkable without reading the attacker's mind.

## Step 5 — Failure signs

Observable signs the threat failed or was blocked: HTTP 401/403, empty
result, control rejection, log entry, error message. At least one.

## Step 6 — Tries and safety

`tries`: number of attempts made or planned (integer ≥ 0).

`safety.possible_damage`: what the scenario could damage — read-only
disclosure, state change, other users' data, code execution. Be honest.

`safety.reset`: how to restore the target and environment after the attempt
(revert data, restart service, clear memory, no reset needed).

## Checks

- [ ] Every `High` threat has status `scenario_written` and at least one
      scenario.
- [ ] Each scenario's `threat_ids` only reference existing threats whose
      `map_path` or `also_involves` includes each covered map ID.
- [ ] Preconditions, steps, success proof, failure signs, tries, and
      safety are all present.
- [ ] Steps follow `map_path` order; planted-text scenarios include both
      planting and read steps.
- [ ] Success proof is observable; failure signs are observable.
- [ ] Safety names possible damage and a reset.

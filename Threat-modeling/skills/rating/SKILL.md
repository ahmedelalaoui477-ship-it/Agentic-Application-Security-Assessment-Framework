---
name: rating
description: Rate likelihood and impact; check controls and unknowns first; normal design behaviour is not a threat; merge threats with the same cause.
---

# Rating

Rate every grounded threat. Load `ground-rules` first; this skill does not
replace it.

## Step 1 — Check controls and unknowns first

Before assigning a level, list every relevant Phase 1 control (`SC-` id)
and say what it does and does not stop on this path. A control never
deletes a threat: if it blocks only one path or is advisory, keep the
threat and say so. If a relevant control exists in the chunk but is never
mentioned, that is a gap — name it.

Name what is still unknown or unverified. If a fact cannot be proven from
the map or code, record it as unknown and set confidence to `Low`. Never
fill a gap with a guess.

## Step 2 — Likelihood

- **High:** normal access, no special conditions. The attacker can reach
  the entry point and perform the steps with ordinary, unauthenticated or
  normally authenticated use.
- **Medium:** needs some condition or luck — a specific role, a particular
  state, a race, a guessed value, or one control partially bypassed.
- **Low:** needs several or rare conditions — chained privileges, an
  uncommon configuration, an insider with rare access, or a condition that
  rarely holds.

Reason must cite map/code facts, not assumptions.

## Step 3 — Impact

- **High:** other users' data, unauthorized actions, or code execution.
- **Medium:** limited data or disruption affecting one user or one
  non-critical operation.
- **Low:** minor — cosmetic, one-user-only read of their own data, or
  negligible disruption.

Reason must cite what the attacker actually reaches on this path.

## Step 4 — Not a threat

Normal design behaviour with no attacker action is not a threat. If there is
no attacker, no asset, no reachable path, and no code evidence of
exploitable behaviour, do not write a threat.

## Step 5 — Merge same cause

If two candidate threats share the same cause, path, and mechanism (even
with different titles or labels), merge them into one threat: one title,
one `map_path`, combined `code_evidence`, one rating. Overlapping threats
that differ in attacker, path, or mechanism are not duplicates — keep both.

## Checks

- [ ] Controls listed with what each does and does not stop.
- [ ] Likelihood level matches the definition; reason cites map/code facts.
- [ ] Impact level matches the definition; reason cites what is reached.
- [ ] Unknowns named where facts are unproven; confidence `Low` then.
- [ ] No threat written for normal design behaviour without attacker action.
- [ ] Threats with the same cause are merged; different attacker/path/mechanism kept separate.

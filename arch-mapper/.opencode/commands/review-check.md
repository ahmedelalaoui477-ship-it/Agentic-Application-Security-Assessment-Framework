---
description: Run the CHECK architecture review against the blind pass and sample
agent: reviewer
---
Run **CHECK** mode from the `arch-review` skill. Arguments: `$ARGUMENTS`

The arguments contain `--target <target>` and `--workspace <workspace>`. Read
`<workspace>/review/blind.yaml`, `<workspace>/architecture/`,
`<workspace>/review/sample.json`, `<workspace>/facts/surface.json`, and the
target code. Do not edit the architecture or the target.

1. Report anything in `blind.yaml` that is missing from the map as `type: gap`, `target: none`.
2. Review every sampled id and give it exactly one verdict: `true`, `false`, or `unverifiable`.
3. Check every dismissed surface item and report an incorrect reason as `type: bad_dismissal`.
4. Check every mapped surface item and report a wrong target as `type: bad_mapping`.

Write `<workspace>/review/review.yaml` in the `arch-review` skill format. Every
finding must cite a real target-relative file and lines, every `false` verdict
must have a matching finding, explanations must stay under 300 characters, and
the report must not contain vulnerability judgments. Write nothing outside the
workspace.

When the prompt asks you to re-check only specific finding targets, read
`<workspace>/fix/findings.yaml`, compare the mapper's changes with the target
code, and update each finding's `status` to one of:

- `resolved` — the map now matches the finding's evidence;
- `still_open` — the defect remains;
- `rebuttal_accepted` — the mapper's rebuttal is correct;
- `rebuttal_rejected` — the rebuttal is wrong or unsupported.

Copy the mapper's rebuttal into the finding's `note` when you accept or reject
it. Keep all other verdicts and findings unchanged during a re-check.

Finish by running:

```bash
python scripts/validate_review.py $ARGUMENTS
```

Fix only `<workspace>/review/review.yaml` and rerun until it exits 0. Never fix
the architecture.

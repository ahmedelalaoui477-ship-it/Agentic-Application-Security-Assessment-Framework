---
description: Resolve review findings in the architecture map
agent: mapper
---
Read `<workspace>/fix/findings.yaml` from the workspace passed in
`$ARGUMENTS`. The arguments contain `--target <target>` and
`--workspace <workspace>`. Every entry without a resolved status is open. For
each open finding, reconcile it with the target code and then either fix the
architecture map under `<workspace>/architecture/` or record a rebuttal.

For a valid finding:

- correct the wrong claim, vague anchor, missing node, bad dismissal, or bad mapping;
- for a blind-pass gap, add the missing item to the architecture (secrets/config
  handling can be one component covering related files);
- keep IDs, `basis`, `file`/`lines`, and accounting coverage consistent.

If the finding is incorrect, do not change the map. Instead write a short,
specific rebuttal in that finding's `note` field in
`<workspace>/fix/findings.yaml`, citing the target file and lines that justify
the current map (for example: template with placeholders only).

Never edit `<workspace>/review/`. The reviewer alone sets finding statuses.
Do not edit the target application. Do not write outside the workspace.

Then run:

```bash
python scripts/validate_architecture.py $ARGUMENTS
```

Fix every error and rerun until the command exits 0. Report which findings were
fixed and which received rebuttals.

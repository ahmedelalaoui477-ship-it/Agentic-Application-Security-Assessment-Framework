---
description: Run the independent BLIND architecture review
agent: reviewer
---
Run **BLIND** mode from the `arch-review` skill. Arguments: `$ARGUMENTS`

The arguments contain `--target <target>` and `--workspace <workspace>`. Read
only the target repository and `<workspace>/facts/surface.json`. Do **not** read
`<workspace>/architecture/` or any existing review before writing your
observation.

Use `rg`, `cat`, `head` and `ls` to inspect the target. Write
`<workspace>/review/blind.yaml` with short, specific lists for entry points,
dangerous operations, trust boundaries, and secrets handling. Include a real
file and line range for every item, overwrite any stale
`<workspace>/review/blind.yaml`, and write nothing outside the workspace.

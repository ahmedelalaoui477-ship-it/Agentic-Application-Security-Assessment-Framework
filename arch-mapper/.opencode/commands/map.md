---
description: Map the architecture of a target app
agent: mapper
---
Map the architecture of the app. Arguments: `$ARGUMENTS`

The arguments contain `--target <target>` and `--workspace <workspace>`. Use
those exact paths. Write only inside the workspace; never modify the target.

Run the surface scan first:

```bash
python scripts/surface_scan.py $ARGUMENTS
```

Then read `<workspace>/facts/surface.json` and write the architecture files to
`<workspace>/architecture/` (create it if needed), including `sinks.yaml`,
`accounting.yaml`, `meta.yaml` and `unknowns.md`. If there are no unknowns,
`unknowns.md` must contain exactly `none recorded`.

Finish by validating and fixing errors until it exits 0:

```bash
python scripts/validate_architecture.py $ARGUMENTS
```

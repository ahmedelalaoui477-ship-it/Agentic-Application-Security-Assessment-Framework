Source: resources/atlas/original/ATLAS-2026.12.yaml

name: Scan for Exposed AI Infrastructure
description: "Adversaries may scan network ports and services to identify deployed AI backends, model-serving endpoints, and AI agent infrastructure reachable over the internet. Self-hosted AI runtimes typically listen on predictable, well-known ports and expose standard API paths, allowing adversaries to efficiently locate candidate hosts and infer the platform running on them. \n\nAfter identifying candidate hosts, adversaries can interact with them directly to confirm live AI services, fingerprint the software stack, and determine version and configuration details. This information can be used to select exploitable targets and tailor subsequent access attempts."
references: []
created-date: '2026-09-15'
modified-date: '2026-09-15'
platforms:
- Cyber
id: AML.T0006.002
maturity: Feasible
uuid: 3b8d64ae-bee7-5aed-9295-6f0c4bbfc996
object-type: technique

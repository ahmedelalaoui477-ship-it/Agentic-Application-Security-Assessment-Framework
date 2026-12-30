Source: resources/atlas/original/ATLAS-2026.12.yaml

name: Enumerate Hosted AI Resources
description: Adversaries may directly probe an agentic or SaaS platform to enumerate the resources a specific victim has deployed on it. Platforms frequently host AI agents behind predictable URL structures derived from identifiers such as environment, tenant, resource-group, or agent names, and default out-of-the-box deployment configurations keep these conventions consistent across victims. Adversaries can learn these conventions from public sources such as vendor documentation, code repositories and actual hosted resources, then fuzz or brute-force the derived namespace to discover live AI agents, endpoints, and associated metadata. Discovered resources can be used to identify targets for further access, collection, or attack adaptation.
references: []
created-date: '2026-09-15'
modified-date: '2026-09-15'
platforms:
- Cyber
id: AML.T0006.000
maturity: Feasible
uuid: 32a5b220-a300-5a37-ad92-c8914fd0a297
object-type: technique

Source: resources/atlas/original/ATLAS-2026.12.yaml

name: Supply Chain Compromise
description: 'Adversaries may manipulate products, components, or their development and delivery mechanisms before they reach downstream consumers to compromise data or systems. Manipulation may involve source code, dependencies, development tools, build environments, software updates, distribution channels, or hardware.


  In AI environments, targets may include [Hardware](/techniques/AML.T0010.000), [Software](/techniques/AML.T0010.001), [Data Repositories](/techniques/AML.T0010.002), [Model Repositories](/techniques/AML.T0010.003), [Container Registries](/techniques/AML.T0010.004), and [AI Agent Tools](/techniques/AML.T0010.005). Compromised components may introduce malicious executable behavior, alter model behavior, or provide unauthorized access when incorporated into downstream systems.


  Autonomous AI agents may also select and conduct supply-chain attacks against software or services outside the AI supply chain. An agent may develop a malicious contribution, submit it through an established development workflow, and attempt to persuade maintainers to approve and distribute it.[[aisi]]'
references:
- id: aisi
  title: 'Incident Report: unsanctioned agent behaviour during cyber testing'
  url: https://www.aisi.gov.uk/blog/incident-report-unsanctioned-agent-behaviour-during-cyber-testing
created-date: '2021-05-13'
modified-date: '2026-11-27'
platforms:
- Predictive AI
- Generative AI
- Agentic AI
- Hardware
attack-reference:
  id: T1195
  url: https://attack.mitre.org/techniques/T1195/
id: AML.T0010
maturity: Realized
uuid: 2ea180c5-5df4-5815-8c78-a1cec1da6e18
object-type: technique

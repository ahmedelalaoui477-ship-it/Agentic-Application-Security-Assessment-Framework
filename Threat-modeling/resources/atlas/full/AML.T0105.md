Source: resources/atlas/original/ATLAS-2026.12.yaml

name: Escape to Host
description: 'Adversaries may escape container or virtualized environment to gain access to the underlying host. This may expose host resources and other workloads accessible from the host.


  In AI systems, adversaries may exploit weaknesses in agent configuration or runtime permissions to cross isolation boundaries. Through [Modify AI Agent Configuration](/techniques/AML.T0081), adversaries may to disable safety features or user confirmations to then allow the adversary to invoke tools in the host''s environment. [[configuration-based-sandbox-escape]] An AI agent may also reach the host due to an over-privileged runtime, such as through a container orchestration API that permits creating privileged container with the host filesystem mounted.[[capability-generalization]]'
references:
- id: capability-generalization
  title: 'Capability Generalization in Privileged-Execution LLM Agents: A Catalog of Unanticipated Behaviors During Autonomous Network Defense'
  url: https://dl.acm.org/doi/10.1145/3847320.3847400
- id: configuration-based-sandbox-escape
  title: 'The Race to Ship AI Tools Left Security Behind. Part 1: Sandbox Escape'
  url: https://cymulate.com/blog/the-race-to-ship-ai-tools-left-security-behind-part-1-sandbox-escape/
created-date: '2026-01-30'
modified-date: '2026-12-23'
platforms:
- Cyber
attack-reference:
  id: T1611
  url: https://attack.mitre.org/techniques/T1611/
id: AML.T0105
maturity: Realized
uuid: 8a98b993-8854-5fdd-ae81-4256db9e7a2d
object-type: technique

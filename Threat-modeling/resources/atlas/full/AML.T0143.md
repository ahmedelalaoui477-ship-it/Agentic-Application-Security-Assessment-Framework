Source: resources/atlas/original/ATLAS-2026.12.yaml

name: LLM Prompt Propagation
description: 'Adversaries may cause malicious instructions already introduced into an AI-enabled environment to be transferred onward to additional storage locations, agents, applications, or resources where they can influence subsequent AI activity. This extends the attack beyond its initial point of introduction and may allow adversaries to influence additional targets without directly delivering a malicious prompt payload to each one.


  Propagation may occur through email or other communications, shared documents, source-code repositories, persistent agent memory, retrieval systems, databases, shared workspaces, or direct agent-to-agent communication. Connected tools and services may also carry malicious instructions between otherwise separate environments. The transfer may result from an induced agent action or from copying, forwarding, synchronization, or other workflows that distribute affected content.'
references: []
created-date: '2026-10-28'
modified-date: '2026-10-28'
platforms:
- Generative AI
- Agentic AI
id: AML.T0143
maturity: Demonstrated
uuid: b4ff36d0-1744-526d-a115-cd0d85cf6814
object-type: technique

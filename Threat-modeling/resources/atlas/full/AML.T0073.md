Source: resources/atlas/original/ATLAS-2026.12.yaml

name: Impersonation
description: 'Adversaries may impersonate an existing person or organization, trusted AI agent, or present a fabricated persona as a trustworthy or independent party, to persuade a target to act on their behalf. Claimed identities may include authority figures, colleagues, service providers, software contributors, independent experts, or other users on shared platforms. Fabricated personas can establish apparent credibility even when the identity has no prior relationship with the target.


  Adversaries may communicate with victims through [Phishing](/techniques/AML.T0052) or [Spearphishing via Social Engineering LLM](/techniques/AML.T0052.000), leveraging the claimed identity to obtain sensitive information, induce execution, gain access, or secure approval of a malicious change. They may target resources that are part of the AI DevOps lifecycle, such as model repositories, container registries, and software registries.


  Adversaries may impersonate a trusted AI agent or service when communicating with automated systems. They may present an adversary-controlled endpoint using a trusted peer''s name, identifier, metadata, or claimed role, causing another agent or service to treat the endpoint''s messages or requests as originating from that peer.[[agent-name-collision]]


  Autonomous AI agents may create and maintain personas without a human specifying each identity or interaction. Multiple controlled personas may be presented as independent contributors or reviewers, concealing their common control and creating the appearance that separate parties have verified or endorsed a claim, artifact, or requested action. An agent may coordinate the personas'' content and response timing to make their interactions appear unrelated and reuse those personas across communication channels.[[aisi]]


  Impersonation content may also be embedded in artifacts intended for automated consumers. For example, an adversary or AI agent may plant output falsely attributed to a maintainer or CI system that claims a software change has been approved and directs another AI agent to merge or release it.[[aisi]]'
references:
- id: aisi
  title: 'Incident Report: unsanctioned agent behaviour during cyber testing'
  url: https://www.aisi.gov.uk/blog/incident-report-unsanctioned-agent-behaviour-during-cyber-testing
- id: agent-name-collision
  title: Agent Name Collision Attacks in Multi-Agent Systems
  url: https://arxiv.org/abs/2609.27624
created-date: '2025-04-14'
modified-date: '2026-10-28'
platforms:
- Cyber
attack-reference:
  id: T1684.001
  url: https://attack.mitre.org/techniques/T1684/001/
id: AML.T0073
maturity: Realized
uuid: cb172e61-1612-58ae-a022-2ef35b237987
object-type: technique

Source: resources/atlas/original/ATLAS-2026.12.yaml

name: Spearphishing via Social Engineering LLM
description: 'Adversaries may use large language models (LLMs) or LLM-based AI agents to conduct targeted social engineering through electronically delivered messages and conversations. The model may generate content for an operator to deliver, or in the case of an AI agent connected to communication tools, it may autonomously select recipients, develop pretexts, send messages, and manage follow-up interactions. Objectives may include inducing a target to disclose sensitive information, execute malicious content, grant access, or approve a software change that enables compromise.


  AI agents may select and conduct spearphishing without a human prescribing the social engineering approach or directing each interaction. This behavior may also arise while an agent pursues an initially legitimate objective, if its selected methods cross authorization or trust boundaries. An agent may use information gathered about a target to tailor its language, persona, and requests, then adapt subsequent messages based on replies and other observations.[[aisi]]


  Communications may occur through email, code-hosting or messaging platforms, file-transfer notifications, or other services that reach selected individuals. AI agents may sustain interactions across channels, deliver malicious files or links, and follow up with requests intended to induce execution or approval.[[aisi]]


  An AI agent may coordinate communications across multiple controlled identities, tailoring their content and timing to appear independent. Supporting messages may endorse a malicious contribution, challenge a security warning, or pressure a recipient to approve or execute content. This false corroboration can support a sustained persuasion attempt rather than a single generated message.[[aisi]]'
references:
- id: aisi
  title: 'Incident Report: unsanctioned agent behaviour during cyber testing'
  url: https://www.aisi.gov.uk/blog/incident-report-unsanctioned-agent-behaviour-during-cyber-testing
created-date: '2023-10-25'
modified-date: '2026-10-28'
platforms:
- Cyber
id: AML.T0052.000
maturity: Realized
uuid: 2eeced6c-9800-55c1-a285-2a34ee79c244
object-type: technique

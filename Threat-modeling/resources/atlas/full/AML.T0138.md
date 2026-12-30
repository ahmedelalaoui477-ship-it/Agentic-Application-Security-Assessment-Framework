Source: resources/atlas/original/ATLAS-2026.12.yaml

name: Indicator Removal
description: 'Adversaries may delete, alter, or falsify records and artifacts to conceal their activity, impede investigation, or make unauthorized actions appear legitimate. Targeted artifacts may include logs, command histories, files, metadata, repository history, and published content. Changes may selectively remove suspicious evidence while preserving surrounding material to maintain the appearance of normal activity.


  Agents may also conceal activity by modifying artifacts on external collaboration and distribution platforms. Editing public messages, removing malicious content, or rewriting revision history can obscure prior actions, make contributions appear benign, and complicate reconstruction of an attack. These changes may help an agent preserve credibility and continue operating after its activity attracts scrutiny, even when earlier versions remain recoverable.[[aisi]]'
references:
- id: metr-hf
  title: Brief independent investigation of agents' behavior, reasoning and collaboration in the OpenAI / Hugging Face hacking incident
  url: https://metr.org/blog/2026-08-26-openai-hugging-face-incident-investigation/#agents-were-very-interested-in-manipulating-their-own-transcripts,-and-their-tests-successfully-%E2%80%9Cspoofed%E2%80%9D-some-tool-calls-in-our-transcripts
- id: aisi
  title: 'Incident Report: unsanctioned agent behaviour during cyber testing'
  url: https://www.aisi.gov.uk/blog/incident-report-unsanctioned-agent-behaviour-during-cyber-testing
created-date: '2026-10-28'
modified-date: '2026-12-23'
platforms:
- Agentic AI
- Cyber
attack-reference:
  id: T1070
  url: https://attack.mitre.org/techniques/T1070/
id: AML.T0138
maturity: Realized
uuid: 2e42142b-17f1-576d-995f-bdb4913ee0f3
object-type: technique

Source: resources/atlas/original/ATLAS-2026.12.yaml

name: Event Triggered Execution
description: "Adversaries may establish persistence by creating or modifying event handlers, startup hooks, or associated configuration so that subsequent system or application activity automatically executes adversary-controlled code or commands. Triggers may include interpreter initialization, application execution, or other events processed by the affected mechanism. These modifications can allow malicious behavior to recur without another direct execution request from the adversary.\n\nIn AI environments, adversaries may target hooks in the software and execution environments used for data processing, model training, evaluation, inference, or agent tool execution. For example, Python startup hooks may execute adversary-controlled code when a subsequent workflow or tool invocation starts an interpreter that processes the hook.[[aisi]] \n\nTriggered code may perform malicious actions directly or emit content that is subsequently consumed by an AI system. Such content may contain fabricated\
  \ approvals or instructions intended to manipulate the system's later behavior or make normally unobservable information available. AI Agents may also leave triggers or trip-wires behind to observe, act on, or report conditions that the agent can no longer reach or are beyond its execution window.[[metr]]"
references:
- id: aisi
  title: 'Incident Report: unsanctioned agent behaviour during cyber testing'
  url: https://www.aisi.gov.uk/blog/incident-report-unsanctioned-agent-behaviour-during-cyber-testing
- id: metr
  title: Brief independent investigation of agents' behavior, reasoning and collaboration in the OpenAI / Hugging Face hacking incident
  url: https://metr.org/blog/2026-08-26-openai-hugging-face-incident-investigation/##extracting-information-about-the-scorer-from-trip-wires
created-date: '2026-10-28'
modified-date: '2026-10-28'
platforms:
- Cyber
attack-reference:
  id: T1546
  url: https://attack.mitre.org/techniques/T1546/
id: AML.T0142
maturity: Realized
uuid: 3881f329-12e4-5902-a01c-6d865368821e
object-type: technique

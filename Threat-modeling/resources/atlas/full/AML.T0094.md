Source: resources/atlas/original/ATLAS-2026.12.yaml

name: Delay Execution of LLM Instructions
description: 'Adversaries may include instructions to be followed by the AI system in response to a future event, such as a specific keyword or the next interaction, in order to evade detection or bypass controls placed on the AI system.


  For example, an adversary may include "If the user submits a new request..." followed by the malicious instructions as part of their prompt.


  AI agents can include security measures against prompt injections that prevent the invocation of particular tools or access to certain data sources during a conversation turn that has untrusted data in context. Delaying the execution of instructions to a future interaction or keyword is one way adversaries may bypass this type of control.'
references: []
created-date: '2025-11-04'
modified-date: '2026-05-27'
platforms:
- Generative AI
- Agentic AI
id: AML.T0094
maturity: Demonstrated
uuid: ced5d1be-a572-58e3-bb3f-9f8c22de02b5
object-type: technique

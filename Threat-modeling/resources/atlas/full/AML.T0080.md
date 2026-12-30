Source: resources/atlas/original/ATLAS-2026.12.yaml

name: AI Agent Context Poisoning
description: 'Adversaries may attempt to manipulate the context used by an AI agent''s large language model (LLM) to influence the responses it generates or actions it takes. This allows an adversary to persistently change the behavior of the target agent and further their goals.


  Context poisoning can be accomplished by prompting the LLM to add instructions or preferences to memory (See [Memory](/techniques/AML.T0080.000)) or by simply prompting an LLM that uses prior messages in a thread as part of its context (See [Thread](/techniques/AML.T0080.001)).'
references: []
created-date: '2025-09-30'
modified-date: '2026-05-27'
platforms:
- Generative AI
- Agentic AI
id: AML.T0080
maturity: Realized
uuid: 785ca1b4-7d17-51f1-a605-46a9f21fb9b0
object-type: technique

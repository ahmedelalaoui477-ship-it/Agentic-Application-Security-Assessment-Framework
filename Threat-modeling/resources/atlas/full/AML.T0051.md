Source: resources/atlas/original/ATLAS-2026.12.yaml

name: LLM Prompt Injection
description: 'Adversaries may introduce malicious instructions into the inputs of a large language model (LLM) to redirect its responses or actions toward an adversary-selected objective. These instructions may cause the model to override application rules, bypass safeguards, or exercise its capabilities in unintended ways.


  Prompt injection exploits the model''s interpretation of instructions and data within its context. Application instructions, user requests, retrieved documents, and tool responses may all influence the model''s next output. An injection succeeds when the model treats adversary-controlled content as authority to change its task, disclose information, or perform an unauthorized action. Payloads may claim to supersede previous instructions, impersonate higher-priority messages, or present malicious actions as prerequisites for completing the legitimate task.


  Adversaries may deliver instructions directly as a user of the targeted LLM application ([Direct](/techniques/AML.T0051.000)) or embed them in external content the application retrieves or processes ([Indirect](/techniques/AML.T0051.001)). Instructions may be conveyed through text, images, audio, or other supported media, including content extracted or transcribed before it reaches the model.


  In AI agents, this influence may induce [AI Agent Tool Invocation](/techniques/AML.T0053) using the agent''s own permissions or permissions delegated by a user. Resulting effects depend on the data and capabilities available to the application and the controls enforced when actions are performed.


  Injected instructions may take effect immediately or specify behavior to perform when a later interaction, keyword, or event occurs. Instructions retained in conversation history or memory may also support [AI Agent Context Poisoning](/techniques/AML.T0080). Adversaries may use [Delay Execution of LLM Instructions](/techniques/AML.T0094) when deferring the behavior allows them to evade detection or bypass controls.'
references:
- id: owasp-prompt-injection
  title: OWASP - LLM01:2025 Prompt Injection
  url: https://genai.owasp.org/llmrisk/llm01-prompt-injection/
- id: nist-adversarial-ml
  title: 'Adversarial Machine Learning: A Taxonomy and Terminology of Attacks and Mitigations'
  url: https://csrc.nist.gov/pubs/ai/100/2/e2025/final
created-date: '2023-10-25'
modified-date: '2026-12-23'
platforms:
- Generative AI
- Agentic AI
id: AML.T0051
maturity: Realized
uuid: 6ff098e9-2864-579e-bebb-a0f1c92ec772
object-type: technique

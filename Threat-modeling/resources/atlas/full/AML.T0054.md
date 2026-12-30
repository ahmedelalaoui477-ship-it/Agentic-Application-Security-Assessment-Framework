Source: resources/atlas/original/ATLAS-2026.12.yaml

name: LLM Jailbreak
description: 'Adversaries may induce a large language model (LLM) to circumvent learned behavioral restrictions to elicit outputs or actions the model is intended to withhold or constrain. These restrictions may reflect safety, security, ethical, legal, or organizational requirements. A jailbroken model may comply with requests that it would ordinarily refuse.


  Adversaries may achieve jailbreaks through crafted prompts that influence the model during an interaction or through model modifications that weaken its learned restrictions. Prompting approaches operate through model inputs, while model modification approaches alter weights or trained components through direct editing or additional training. The resulting behavior may be limited to a particular interaction or persist while modified weights or components are in use.


  Jailbreaks may enable adversaries to obtain restricted information (e.g., [Data from AI Services](/techniques/AML.T0085), [Discover LLM System Information](/techniques/AML.T0069)), generate harmful content (e.g., [Generate Malicious Commands](/techniques/AML.T0102), [Spearphishing via Social Engineering LLM](/techniques/AML.T0052.000)), or induce an AI agent to invoke tools or perform restricted actions (e.g., [AI Agent Tool Invocation](/techniques/AML.T0053)). The actions available to the adversary also depend on the surrounding system''s permissions and enforcement mechanisms.'
references: []
created-date: '2023-10-25'
modified-date: '2026-12-23'
platforms:
- Generative AI
- Agentic AI
id: AML.T0054
maturity: Realized
uuid: 9bf148ad-b901-5aeb-a029-6c0a8ce0a564
object-type: technique

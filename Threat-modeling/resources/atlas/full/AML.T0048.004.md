Source: resources/atlas/original/ATLAS-2026.12.yaml

name: AI Intellectual Property Theft
description: 'Adversaries may appropriate AI-related intellectual property in a manner that causes economic or competitive harm to the victim organization. Targeted material may include model architectures and weights, training data, or model behaviors and capabilities.


  Adversaries may steal AI models or other artifacts via exfiltration from the victim system. Access may be obtained through [Valid Accounts](/techniques/AML.T0012), exposed storage, misconfigured permissions, or exploitation of systems that store or serve the AI artifacts. Alternatively, adversaries may collect [Outputs from AI Models](/techniques/AML.T0135) to [Replicate AI Model Behavior](/techniques/AML.T0005) without obtaining the original model artifacts. Model training approaches include knowledge distillation, fine-tuning, and reinforcement learning.


  Adversaries may use a stolen or replicated model internally themselves, sell or distribute it, offer competing AI services, or incorporate its capabilities into their own products without compensating the model owner. Possession of the model also allows adversaries to modify or fine-tune it and operate outside the original provider''s access controls, usage restrictions, and monitoring. These activities may reduce the victim''s competitive advantage and undermine the exclusivity of proprietary AI capabilities.'
references: []
created-date: '2021-05-13'
modified-date: '2026-11-27'
platforms:
- Predictive AI
- Generative AI
- Agentic AI
- Cyber
id: AML.T0048.004
maturity: Realized
uuid: 73772ced-edba-578c-bacd-703e082a9c57
object-type: technique

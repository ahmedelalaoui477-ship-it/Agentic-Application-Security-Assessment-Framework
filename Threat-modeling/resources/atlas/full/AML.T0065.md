Source: resources/atlas/original/ATLAS-2026.12.yaml

name: LLM Prompt Crafting
description: 'Adversaries may use their acquired knowledge of the target generative AI system to craft prompts that bypass its defenses and allow malicious instructions to be executed. They may iterate on prompts to ensure that they work as intended consistently.


  Adversaries may also craft systematic sets of prompts to collect [Outputs from AI Models](/techniques/AML.T0135) for selected model capabilities and subsequently [Replicate AI Model Behavior](/techniques/AML.T0005). These sets may use repeated structures and variations to obtain domain-specific responses, reasoning explanations (including hidden chain-of-thought), rubric-based evaluations, or other tasks suitable for training other models. Reported distillation campaigns have targeted reasoning, coding, tool use, computer use, and other capabilities.[[anthropic]][[google]][[cisa]] Individual prompts need not contain an obviously malicious instruction or bypass a guardrail. Their adversarial purpose may only be discernable in aggregate.[[anthropic]]'
references:
- id: anthropic
  title: Detecting and preventing distillation attacks
  url: https://www.anthropic.com/news/detecting-and-preventing-distillation-attacks
- id: google
  title: 'GTIG AI Threat Tracker: Distillation, Experimentation, and (Continued) Integration of AI for Adversarial Use'
  url: https://cloud.google.com/blog/topics/threat-intelligence/distillation-experimentation-integration-ai-adversarial-use
- id: cisa
  title: China-Based Artificial Intelligence Companies Conducting Industrial-Scale Distillation Campaigns Against U.S. AI Companies
  url: https://www.cisa.gov/news-events/cybersecurity-advisories/aa26-251a
created-date: '2025-03-12'
modified-date: '2026-10-28'
platforms:
- Generative AI
- Agentic AI
id: AML.T0065
maturity: Realized
uuid: 6e148299-0460-5d0b-9741-467437464d3d
object-type: technique

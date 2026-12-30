Source: resources/atlas/original/ATLAS-2026.12.yaml

name: Resource-Intensive Queries
description: 'Adversaries may craft inputs specifically designed to increase the compute resources required for processing.


  For generative AI models, adversaries may use long input sequences, requests for extremely long outputs, or prompts that require complex reasoning as strategies for increasing compute costs [[genai]]. For vision and language models, "sponge examples" [[arxiv]] can be used to maximize energy consumption and decision latency.

  Utilizing fewer resource-intensive queries instead of simply flooding the model with excessive queries may be more difficult to detect and block or limit.'
references:
- id: arxiv
  title: '[2006.03463] Sponge Examples: Energy-Latency Attacks on Neural Networks'
  url: https://arxiv.org/abs/2006.03463
- id: genai
  title: OWASP Top 10 for LLM Applications 2025
  url: https://genai.owasp.org/resource/owasp-top-10-for-llm-applications-2025/
created-date: '2026-03-30'
modified-date: '2026-05-27'
platforms:
- Predictive AI
- Generative AI
- Agentic AI
id: AML.T0034.001
maturity: Feasible
uuid: c54f84ef-93fd-560c-bbbb-5490753a2f97
object-type: technique

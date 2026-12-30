Source: resources/atlas/original/ATLAS-2026.12.yaml

name: Conversation Context and Memory
description: 'Adversaries may collect sensitive information from an AI service''s current or stored interactions and memory. This may include user messages, model responses, conversation summaries, and retained user facts and preferences.


  Adversaries may induce the service to reveal information available in its current context or retrieve information retained across sessions. Collection may also occur through interfaces that expose conversation histories or memory records. The information may reveal private user activity, organizational information, or details useful for subsequent adversarial operations.'
references:
- id: owasp-llm02
  title: LLM02:2025 Sensitive Information Disclosure
  url: https://genai.owasp.org/llmrisk/llm022025-sensitive-information-disclosure/
- id: nist-advml-taxonomy
  title: 'Adversarial Machine Learning: A Taxonomy and Terminology of Attacks and Mitigations'
  url: https://csrc.nist.gov/pubs/ai/100/2/e2025/final
created-date: '2023-10-25'
modified-date: '2026-10-28'
platforms:
- Generative AI
- Agentic AI
id: AML.T0085.002
maturity: Demonstrated
uuid: 07466519-8d5c-577e-a78e-781382af1d72
object-type: technique

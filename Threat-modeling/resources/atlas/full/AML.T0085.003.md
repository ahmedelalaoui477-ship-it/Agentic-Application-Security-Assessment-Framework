Source: resources/atlas/original/ATLAS-2026.12.yaml

name: System Instructions
description: 'Adversaries may collect non-public instructions used to configure the behavior of an AI model or agent. These may include system prompts or application-specific rules governing tasks, tool use, response formatting, and handling of sensitive information.


  Adversaries may request that the service reproduce, summarize, or transform its instructions, or use [LLM Prompt Injection](/techniques/AML.T0051) or [LLM Jailbreak](/techniques/AML.T0054) to induce disclosure. Collection may reveal complete instructions or selected portions across multiple responses.


  Collected instructions may expose proprietary application logic, internal workflows, tool descriptions, or sensitive information embedded in the instructions. This information may support replication of application behavior or help adversaries tailor subsequent attacks.'
references:
- id: owasp-system-prompt-leakage
  title: LLM07:2025 System Prompt Leakage
  url: https://genai.owasp.org/llmrisk/llm072025-system-prompt-leakage
created-date: '2023-10-25'
modified-date: '2026-10-28'
platforms:
- Generative AI
- Agentic AI
id: AML.T0085.003
maturity: Feasible
uuid: ebfd71bd-35d2-5dc4-9a7d-48f41ec91ac8
object-type: technique

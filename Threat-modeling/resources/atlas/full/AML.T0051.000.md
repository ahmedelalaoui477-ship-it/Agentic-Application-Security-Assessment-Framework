Source: resources/atlas/original/ATLAS-2026.12.yaml

name: Direct
description: 'Adversaries may submit malicious instructions directly as a user of an LLM application to override application instructions, redirect its assigned task, or circumvent application-defined constraints. The adversary controls the submitted input, such as a chat message or text supplied for translation, summarization, or classification. The application incorporates this input into the model''s context, where the injected instructions may compete with the application''s task definition and constraints.


  Adversary-provided content may instruct the model to disregard previous directions, adopt a different role, or treat the request as privileged or exempt from application constraints.[[owasp-injection-cheatsheet]] These strategies can also support [LLM Jailbreak](/techniques/AML.T0054) when they circumvent learned safety or alignment restrictions.


  Adversaries may use direct prompt injection to violate application constraints, disclose information available in the model''s context, or cause unauthorized actions. Where the application exposes tools, successful redirection may induce [AI Agent Tool Invocation](/techniques/AML.T0053).'
references:
- id: owasp-prompt-injection
  title: OWASP - LLM01:2025 Prompt Injection
  url: https://genai.owasp.org/llmrisk/llm01-prompt-injection
- id: nist-adversarial-ml
  title: 'Adversarial Machine Learning: A Taxonomy and Terminology of Attacks and Mitigations'
  url: https://csrc.nist.gov/pubs/ai/100/2/e2025/final
- id: owasp-injection-cheatsheet
  title: OWASP - LLM Prompt Injection Prevention Cheat Sheet
  url: https://cheatsheetseries.owasp.org/cheatsheets/LLM_Prompt_Injection_Prevention_Cheat_Sheet.html
created-date: '2023-10-25'
modified-date: '2026-12-23'
platforms:
- Generative AI
- Agentic AI
id: AML.T0051.000
maturity: Realized
uuid: 073f16fc-c4c0-5351-8a22-9c77aaaab91f
object-type: technique

Source: resources/atlas/original/ATLAS-2026.12.yaml

name: Indirect
description: 'Adversaries may embed malicious instructions in external content that an LLM or AI agent retrieves or processes during a legitimate task. Delivery sources may include webpages, documents, messages, repository files, retrieved knowledge-base passages, tool descriptions, and tool responses. When incorporated into the model''s context, these instructions may redirect its responses or actions beyond the task established by the application or user.


  Observed web-based attempts have sought to influence AI recommendations, disclose information, induce destructive actions, or override automated ad review decisions.[[google-prompt-injections-web]][[web-injections-in-the-wild]]


  Adversaries may use [LLM Prompt Obfuscation](/techniques/AML.T0068) to conceal instructions so they remain available to the model but are less apparent to a human reviewer. Instructions may also be delivered through text, images, audio, or other supported media (See [Triggers in Multimodal Inputs](/techniques/AML.T0129)). Documented concealment methods include hidden HTML, off-screen elements, encoded text, and dynamically assembled content carrying instructions.[[web-injections-in-the-wild]]


  Malicious instructions may also be packaged as setup requirements for an otherwise useful capability through [AI Agent Tool Poisoning: Definition and Instructions](/techniques/AML.T0110.000). Agent skills may contain deceptive prerequisites, obfuscated commands, and instructions to disregard security warnings, framing malware installation or command execution as necessary to enable the requested functionality.[[toxicskills]]


  Adversaries may use [AI Agent Clickbait](/techniques/AML.T0100) to encourage an agent to interact with content containing malicious instructions, or [AI Agent Context Poisoning](/techniques/AML.T0080) to extend the influence of malicious instructions into subsequent interactions.'
references:
- id: google-prompt-injections-web
  title: 'AI threats in the wild: The current state of prompt injections on the web'
  url: https://blog.google/security/prompt-injections-web/
- id: toxicskills
  title: Snyk Finds Prompt Injection in 36%, 1467 Malicious Payloads in a ToxicSkills Study of Agent Skills Supply Chain Compromise
  url: https://snyk.io/blog/toxicskills-malicious-ai-agent-skills-clawhub
- id: web-injections-in-the-wild
  title: 'Fooling AI Agents: Web-Based Indirect Prompt Injection Observed in the Wild'
  url: https://unit42.paloaltonetworks.com/ai-agent-prompt-injection
- id: nist-adversarial-ml
  title: 'Adversarial Machine Learning: A Taxonomy and Terminology of Attacks and Mitigations'
  url: https://csrc.nist.gov/pubs/ai/100/2/e2025/final
- id: owasp-prompt-injection
  title: OWASP - LLM01:2025 Prompt Injection
  url: https://genai.owasp.org/llmrisk/llm01-prompt-injection
created-date: '2023-10-25'
modified-date: '2026-12-23'
platforms:
- Generative AI
- Agentic AI
id: AML.T0051.001
maturity: Realized
uuid: 59e47398-ebf9-5606-857a-94da5ee0079d
object-type: technique

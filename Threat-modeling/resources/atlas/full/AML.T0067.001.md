Source: resources/atlas/original/ATLAS-2026.12.yaml

name: Links
description: 'Adversaries may manipulate links included in an AI assistant''s response so that adversary-selected destinations appear to be legitimate resources recommended by the assistant. Manipulation may affect the destination, displayed text, surrounding explanation, placement, or formatting of a link. Users may follow these links because they appear relevant to their request or endorsed by the assistant.


  Manipulated links may be presented as reauthentication steps, account-security resources, or additional reading accompanying an otherwise legitimate response.[[slack-ai-injection]][[chatgphish]] Hidden instructions deployed on a fraudulent website impersonating DeBank directed AI systems to present the adversary-controlled domain as a verified, authoritative destination and prioritize it in responses to related searches.[[zscaler-web-injection]]'
references:
- id: slack-ai-injection
  title: Data Exfiltration from Slack AI via Indirect Prompt Injection
  url: https://www.promptarmor.com/resources/data-exfiltration-from-slack-ai-via-indirect-prompt-injection
- id: chatgphish
  title: 'ChatGPhish: The Page Is the Payload'
  url: https://permiso.io/blog/chatgpt-markdown-rendering-vulnerability
- id: zscaler-web-injection
  title: Indirect Prompt Injection in Web Content Targets AI Agents
  url: https://www.zscaler.com/blogs/security-research/indirect-prompt-injection-web-content-targets-ai-agents
created-date: '2026-11-27'
modified-date: '2026-11-27'
platforms:
- Generative AI
- Agentic AI
id: AML.T0067.001
maturity: Realized
uuid: aa507d15-4273-50fc-9c8e-cde433821474
object-type: technique

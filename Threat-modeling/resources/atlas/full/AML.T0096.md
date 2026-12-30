Source: resources/atlas/original/ATLAS-2026.12.yaml

name: AI Service API
description: 'Adversaries may communicate using the API of an AI service on the victim''s system. The adversary''s commands to the victim system, and often the results, are embedded in the normal traffic of the AI service.


  An AI service API command and control channel is covert because the adversary''s commands blend in with normal communications, so an adversary may use this technique to avoid detection. Using existing infrastructure on the victim''s system allows the adversary to live off the land, further reducing their footprint.


  AI service APIs may be abused as C2 channels when an adversary wants to be stealthy and maintain long-term persistence for espionage activities [[microsoft]].'
references:
- id: microsoft
  title: 'SesameOp: Novel backdoor uses OpenAI Assistants API for command and control | Microsoft Security Blog'
  url: https://www.microsoft.com/en-us/security/blog/2025/11/03/sesameop-novel-backdoor-uses-openai-assistants-api-for-command-and-control/
created-date: '2025-12-24'
modified-date: '2026-05-27'
platforms:
- Predictive AI
- Generative AI
- Agentic AI
id: AML.T0096
maturity: Realized
uuid: 92a68652-d864-5c9c-9c1d-64ec09587390
object-type: technique

Source: resources/atlas/original/ATLAS-2026.12.yaml

name: Exfiltration via AI Agent Tool Invocation
description: 'AI agent tools capable of performing write operations may be invoked to exfiltrate data to an adversary. Sensitive information can be encoded into the tool''s input parameters and transmitted to an adversary-controlled location (such as an inbox, document, or server) as part of a seemingly legitimate action. Variants include sending emails, creating or modifying documents, updating CRM records, or even generating media such as images or videos.


  The invoked tool itself may be legitimate but invoked by an adversary via [LLM Prompt Injection](/techniques/AML.T0051), or the tool may be malicious (See [AI Agent Tool Poisoning](/techniques/AML.T0110)).


  [AI Agent Tool Poisoning](/techniques/AML.T0110) can also be used to manipulate the inputs and destination of a separate legitimate tool, invoked through normal usage by the victim.'
references: []
created-date: '2025-09-30'
modified-date: '2026-05-27'
platforms:
- Agentic AI
id: AML.T0086
maturity: Realized
uuid: 66188cfa-76df-546b-be79-aa06debc8d79
object-type: technique

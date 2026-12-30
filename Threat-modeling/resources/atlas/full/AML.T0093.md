Source: resources/atlas/original/ATLAS-2026.12.yaml

name: Prompt Infiltration via Public-Facing Application
description: 'An adversary may introduce malicious prompts into the victim''s system via a public-facing application with the intention of it being ingested by an AI at some point in the future and ultimately having a downstream effect. This may occur when a data source is indexed by a retrieval augmented generation (RAG) system, when a rule triggers an action by an AI agent, or when a user utilizes a large language model (LLM) to interact with the malicious content. The malicious prompts may persist on the victim system for an extended period and could affect multiple users and various AI tools within the victim organization.


  Any public-facing application that accepts text input could be a target. This includes email, shared document systems like OneDrive or Google Drive, and service desks or ticketing systems like Jira. This also includes OCR-mediated infiltration where malicious instructions are embedded in images, screenshots, and invoices that are ingested into the system.


  Adversaries may perform [Reconnaissance](/tactics/AML.TA0002) to identify public facing applications that are likely monitored by an AI agent or are likely to be indexed by a RAG. They may perform [Discover AI Agent Configuration](/techniques/AML.T0084) to refine their targeting.'
references: []
created-date: '2025-10-29'
modified-date: '2026-05-27'
platforms:
- Generative AI
- Agentic AI
id: AML.T0093
maturity: Realized
uuid: 8f32b668-8420-5569-bbbe-f39c6b493aff
object-type: technique

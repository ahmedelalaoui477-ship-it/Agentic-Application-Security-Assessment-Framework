Source: resources/atlas/original/ATLAS-2026.12.yaml

name: Data from AI Services
description: 'Adversaries may use their access to victim AI-enabled services to collect proprietary or otherwise sensitive information available to the system. As organizations adopt generative and agentic AI in centralized services for accessing an organization''s data they become increasingly valuable targets for adversaries.


  Adversaries may prompt a large language model or AI agent to retrieve internal documents from [RAG Databases](/techniques/AML.T0085.000) or obtain records from organizational systems through [AI Agent Tools](/techniques/AML.T0085.001). They may also elicit protected information from users'' [Conversation Context and Memory](/techniques/AML.T0085.002) or recover hidden [System Instructions](/techniques/AML.T0085.003). The information available to the AI system may exceed what the adversary can access directly, including data belonging to other users or resources accessible through the service''s permissions.


  Adversaries may request information directly, supply contextual cues, or construct multi-turn interactions that encourage disclosure. Ordinary-looking requests may succeed where authorization, context isolation, or disclosure controls are inadequate, while [LLM Jailbreak]( /techniques/AML.T0054) may allow the adversary to overcome restrictions or model guardrails. Collected information may be returned through an [Exfiltration via AI Inference API](/techniques/AML.T0024) or [Exfiltration via AI User Interface](/techniques/AML.T0136), or transmitted elsewhere through [Exfiltration via AI Agent Tool Invocation](/techniques/AML.T0086).'
references: []
created-date: '2025-09-30'
modified-date: '2026-10-28'
platforms:
- Generative AI
- Agentic AI
id: AML.T0085
maturity: Demonstrated
uuid: 536e5c26-d36d-583d-a441-bc259d170fab
object-type: technique

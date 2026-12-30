Source: resources/atlas/original/ATLAS-2026.12.yaml

name: Generate Malicious Commands
description: 'Adversaries may use large language models (LLMs) to dynamically generate malicious commands from natural language. Dynamically generated commands may be harder to detect as the attack signature is constantly changing. AI-generated commands may also allow adversaries to more rapidly adapt to different environments and adjust their tactics.


  Adversaries may utilize LLMs present in the victim''s environment or call out to externally hosted services. [APT28](https://attack.mitre.org/groups/G0007) utilized a model hosted on HuggingFace in a campaign with their LAMEHUG malware [[logpoint]]. In either case prompts to generate malicious code can blend in with normal traffic.'
references:
- id: logpoint
  title: 'LAMEHUG: APT28''s First AI-Powered Malware Explained | Guardsix'
  url: https://logpoint.com/en/blog/apt28s-new-arsenal-lamehug-the-first-ai-powered-malware
created-date: '2025-11-25'
modified-date: '2026-05-27'
platforms:
- Cyber
id: AML.T0102
maturity: Realized
uuid: 4c46c93f-47b3-5ace-8c6c-a15cb1a55dd2
object-type: technique

Source: resources/atlas/original/ATLAS-2026.12.yaml

name: Drive-by Compromise
description: 'Adversaries may gain access to an AI system through a user visiting a website over the normal course of browsing, or an AI agent retrieving information from the web on behalf of a user. Websites can contain an [LLM Prompt Injection](/techniques/AML.T0051) which, when executed, can change the behavior of the AI model.


  The same approach may be used to deliver other types of malicious code that don''t target AI directly (See [Drive-by Compromise in ATT&CK](https://attack.mitre.org/techniques/T1189/)).'
references: []
created-date: '2025-04-16'
modified-date: '2026-05-27'
platforms:
- Cyber
attack-reference:
  id: T1189
  url: https://attack.mitre.org/techniques/T1189/
id: AML.T0078
maturity: Demonstrated
uuid: ebf8a653-b5cf-562e-be14-0cc5c0b1217a
object-type: technique

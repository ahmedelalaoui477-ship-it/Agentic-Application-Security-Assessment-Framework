Source: resources/atlas/original/ATLAS-2026.12.yaml

name: Obfuscated Files or Information
description: 'Adversaries may attempt to make an executable or file difficult to discover or analyze by encrypting, encoding, or otherwise obfuscating its contents on the system or in transit. This is common behavior that can be used across different platforms and the network to evade defenses.


  Obfuscation may target AI-enabled defensive systems, including malware classifiers, content filters, secret scanners, and automated review systems. Content that appears benign or incomplete to a person or detector may be decoded, assembled, or interpreted by a downstream application, tool, or compromised system.


  Adversaries may also use AI models to rewrite or obfuscate malicious code to evade static signature-based detection. Malware may request rewrites of selected code segments or its complete source during execution, then incorporate the returned code or save a modified copy for subsequent execution. Repeated regeneration may change the malware''s code representation while attempting to preserve its functionality and avoid signatures that match known code patterns.[[gtig]]'
references:
- id: gtig
  title: 'GTIG AI Threat Tracker: Advances in Threat Actor Usage of AI Tools'
  url: https://cloud.google.com/blog/topics/threat-intelligence/threat-actor-usage-of-ai-tools
created-date: '2026-08-31'
modified-date: '2026-12-23'
platforms:
- Predictive AI
- Cyber
attack-reference:
  id: T1027
  url: https://attack.mitre.org/techniques/T1027/
id: AML.T0123
maturity: Realized
uuid: 159f62ec-7250-56a9-be1a-21bc21ca5095
object-type: technique

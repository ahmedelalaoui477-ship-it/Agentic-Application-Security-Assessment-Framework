Source: resources/atlas/original/ATLAS-2026.12.yaml

name: OS Credential Dumping
description: 'Adversaries may extract credentials from OS caches, application memory, or other sources on a compromised system. Credentials are often in the form of a hash or clear text, and can include usernames and passwords, application tokens, or other authentication keys.


  Credentials can be used to perform [Lateral Movement](/tactics/AML.TA0015) to access other AI services such as AI agents, LLMs, or AI inference APIs. Credentials could also give an adversary access to other software tools and data sources that are part of the AI DevOps lifecycle.'
references: []
created-date: '2025-10-27'
modified-date: '2026-05-27'
platforms:
- Cyber
attack-reference:
  id: T1003
  url: https://attack.mitre.org/techniques/T1003/
id: AML.T0090
maturity: Demonstrated
uuid: a3c78531-c795-507b-8cfd-4ad6ed57d217
object-type: technique

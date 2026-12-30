Source: resources/atlas/original/ATLAS-2026.12.yaml

name: Web Session Cookie
description: 'Adversaries may use stolen web session cookies to authenticate to AI-enabled applications and supporting services as another user. This technique may bypass some multi-factor authentication controls because the session represented by the cookie has already been authenticated.


  Authentication cookies are commonly used by web applications and cloud-based services after a user has authenticated, allowing the user to continue using the service without repeatedly passing credentials. These cookies may remain valid for extended periods of time. After obtaining a cookie through [Steal Web Session Cookie](/techniques/AML.T0113), an adversary may import the cookie into a browser or automated client they control and access the corresponding application as the victim while the session remains active.


  In attacks on AI systems, web session cookies may grant access to AI chat histories, AI agent control panels, model provider dashboards, customer support systems, retrieval or knowledge management interfaces, or AI DevOps resources. If the stolen cookie belongs to an operator, support agent, developer, or administrator, the adversary may be able to view sensitive conversations, manipulate agent configuration, access private data available through AI tools, or perform actions with the victim account''s permissions.'
references: []
created-date: '2026-06-30'
modified-date: '2026-06-30'
platforms:
- Cyber
attack-reference:
  id: T1550.004
  url: https://attack.mitre.org/techniques/T1550/004
id: AML.T0091.001
maturity: Demonstrated
uuid: af720af7-083e-5229-9ef1-ac43b6a8f470
object-type: technique

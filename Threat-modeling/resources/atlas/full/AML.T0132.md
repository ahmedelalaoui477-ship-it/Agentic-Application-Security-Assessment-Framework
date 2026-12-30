Source: resources/atlas/original/ATLAS-2026.12.yaml

name: Misconfigured or Publicly Exposed AI Services
description: 'AI agents and LLM platforms are deployed across diverse architectures, including standalone servers, SaaS platforms, and low-code builders. All of these often have misconfigured access controls, ranging from missing authentication in LLM runtimes to permissive public access settings, that significantly expand their attack surface.


  An AI agent''s security posture affects how attackers are able to explore which agentic attack surface is available to them and directly either expands or limits an adversary''s ability to discover and interact with a target''s AI agents. For example, one internet-facing AI service could be more easily discoverable by any unauthenticated user, while another may require compromised credentials to even be discovered.


  Adversaries may discover and interact with AI agents and LLM services as unauthenticated users via a combination of various OSINT and active scanning methods. These could include using search engines to discover accessible agentic deployments (See [Search Open Technical Databases](/techniques/AML.T0000)), search backlinks which could indicate existing or open agents which have been embedded in frontends (See [Search Open Websites/Domains](/techniques/AML.T0095)), or directly scanning a target''s AI infrastructure (See [Active Scanning](/techniques/AML.T0006)).'
references: []
created-date: '2026-09-15'
modified-date: '2026-09-15'
platforms:
- Predictive AI
- Generative AI
- Agentic AI
id: AML.T0132
maturity: Demonstrated
uuid: ca156987-1511-5073-8ac0-70d2639b4214
object-type: technique

Source: resources/atlas/original/ATLAS-2026.12.yaml

name: Active Scanning
description: 'Adversaries may actively scan for publicly reachable AI systems and resources for targeting. They may identify resources or systems that are misconfigured or are known vulnerable versions. This is distinct from other reconnaissance techniques that do not involve direct interaction with the victim system.


  Since AI systems are often deployed in cloud environments, adversaries can use various enumeration methods to effectively discover AI systems and uncover information about their supporting underlying platforms. For agentic and SaaS-hosted systems, the victim system can include the shared platform and provider control plane on which the victim''s agents are deployed.


  Adversaries may probe the victim system to gather information and metadata for targeting, or actively scan for specific open ports on a potential victim''s network or accessible deployed servers, with the goal of locating different types of deployed AI services. These methods could also include directly scanning a target''s assets for publicly available AI agents, or for accessible agentic chat interfaces on SaaS platforms (ex: [Copilot Studio Hunter](https://github.com/mbrg/power-pwn/wiki/Modules:-Copilot-Studio-Hunter-%E2%80%90-Enum)).


  Information gained from Active Scanning may yield targets that provide opportunities for other forms of reconnaissance such as [Search Open Technical Databases](/techniques/AML.T0000), [Search Open Websites/Domains](/techniques/AML.T0095), [Search Open AI Vulnerability Analysis](/techniques/AML.T0001), or [Gather RAG-Indexed Targets](/techniques/AML.T0064).'
references: []
created-date: '2021-05-13'
modified-date: '2026-09-15'
platforms:
- Predictive AI
- Generative AI
- Agentic AI
- Cyber
attack-reference:
  id: T1595
  url: https://attack.mitre.org/techniques/T1595/
id: AML.T0006
maturity: Realized
uuid: cbebfc30-9124-5c7e-915c-d4af59ddb34e
object-type: technique

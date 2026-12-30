Source: resources/atlas/original/ATLAS-2026.12.yaml

name: Compromise Infrastructure
description: 'Adversaries may compromise third-party infrastructure and repurpose it to support attacks against AI systems. Rather than buying, leasing, registering, or otherwise legitimately acquiring a resource, the adversary gains unauthorized control of infrastructure owned or operated by another party.


  Compromised infrastructure may include physical or cloud servers, domains, network devices, third-party web and DNS services, software or artifact repositories, development workspaces, compute services, and other externally hosted resources.


  In operations involving AI systems, adversaries may compromise infrastructure used for model development, artifact hosting, dataset processing, evaluation, inference, agent tooling, or AI operations. They may repurpose this infrastructure to host malicious artifacts, stage payloads, run tools or agents, relay traffic, capture credentials, provide command and control, process collected data, or launch attacks against additional systems.


  Compromised infrastructure may appear trustworthy because it uses a legitimate provider, established domain, valid certificate, reputable service, or expected AI development platform. It may also provide network access, compute resources, service identities, or trusted relationships that would be difficult for the adversary to establish directly.'
references: []
created-date: '2026-08-31'
modified-date: '2026-08-31'
platforms:
- Cyber
attack-reference:
  id: T1584
  url: https://attack.mitre.org/techniques/T1584/
id: AML.T0128
maturity: Realized
uuid: 60f39cf9-37d9-552c-a0ee-76da5f2722bc
object-type: technique

Source: resources/atlas/original/ATLAS-2026.12.yaml

name: Centralized AI Service Request Routing
description: 'Adversaries may distribute coordinated AI service requests across multiple pathways to impede detection, conceal the coordinated nature of the requests, and evade AI provider enforcement. Distributing activity can limit the portion of an operation visible through any individual account or pathway, obscuring its aggregate scale and common objective.


  Adversaries may use centralized routing infrastructure to divide a workload or prompt suite across multiple pathways, including various service APIs, cloud-hosted endpoints, third-party aggregators or relays, and account pools. Routers may rotate identities and request pathways, mix adversarial requests with unrelated customer traffic, and automatically redirect requests when requests are blocked. These capabilities allow adversaries to maintain coordinated operations while making the activity appear to originate from unrelated users or services.


  Adversaries may also use routing infrastructure to centrally optimize API costs and sustain distributed operations within available quotas and budgets. This may include prioritizing cost-efficient access pathways, allocating quotas across accounts to align with operational budgets, segmenting accounts by purpose, and organizing requests to maximize cache reuse. Centralized routing may coordinate shifts across accounts, providers, or pathways in response to pricing or rate-limit changes, enabling an operation to adapt while continuing to obscure its common control and aggregate activity.


  This behavior may be implemented via proxy services (See  [Acquire Infrastructure: AI Service Proxies](/techniques/AML.T0008.005)), multiple cloud instances, IP pools, coordination across multiple accounts, or other distributed infrastructure.'
references:
- id: anthropic
  title: Detecting and preventing distillation attacks
  url: https://www.anthropic.com/news/detecting-and-preventing-distillation-attacks
- id: cisa
  title: China-Based Artificial Intelligence Companies Conducting Industrial-Scale Distillation Campaigns Against U.S. AI Companies
  url: https://www.cisa.gov/news-events/cybersecurity-advisories/aa26-251a
created-date: '2026-10-28'
modified-date: '2026-11-27'
platforms:
- Cyber
id: AML.T0140
maturity: Realized
uuid: 1a4072eb-a384-5990-a9cd-a1bc5162efb7
object-type: technique

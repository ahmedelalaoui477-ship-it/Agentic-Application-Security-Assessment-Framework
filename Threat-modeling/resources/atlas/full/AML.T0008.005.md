Source: resources/atlas/original/ATLAS-2026.12.yaml

name: AI Service Proxies
description: 'Adversaries may acquire proxy infrastructure that mediates access to AI services. Proxies can provide a common interface to multiple upstream accounts or providers while concealing underlying credentials from downstream users. Adversaries may purchase access to existing proxy services from commercial operators or gray-market resellers, or deploy publicly available proxy software on their own infrastructure.


  Proxy infrastructure may route requests across provider APIs, cloud endpoints, aggregators, and account pools based on service health, availability, quotas, or cost, with failover when access is disrupted.[[cisa]] Operators may rotate or replace accounts and mix coordinated requests with unrelated customer traffic, enabling access from restricted regions as well as complicating detection and attribution (See [Centralized AI Service Request Routing](/techniques/AML.T0140)).[[anthropic]][[chinatalk]] Adversaries may deliberately utilize proxies for [Stealth](/tactics/AML.TA0007) (See [Centralized AI Service Request Routing](/techniques/AML.T0140) and [AI Service Request Metadata Sanitization](/techniques/AML.T0141)).


  AI service proxy infrastructure may be used as "transfer stations" for gray-market resale. Their upstream suppliers may [Establish Accounts](/techniques/AML.T0021) through bulk registration, supported by verification and payment intermediaries, while operators pool capacity from promotional credits, discounted access, unused quotas, or shared subscriptions.[[chinatalk]] Proxy infrastructure may also use [Valid Accounts]( /techniques/AML.T0012) obtained through credential theft as observed in [LLMjacking]( /studies/AML.CS0030) campaigns.[[sysdig]]


  Adversaries have used proxy services to route requests and collect responses for model distillation campaigns.[[anthropic]][[cisa]] Adversaries may collect [Outputs from AI Models](/techniques/AML.T0135) and use them to [Replicate Behavior from Model Outputs](/techniques/AML.T0005.001).'
references:
- id: anthropic
  title: Detecting and preventing distillation attacks \ Anthropic
  url: https://www.anthropic.com/news/detecting-and-preventing-distillation-attacks
- id: sysdig
  title: 'LLMjacking: Stolen Cloud Credentials Used in New AI Attack | Sysdig'
  url: https://sysdig.com/blog/llmjacking-stolen-cloud-credentials-used-in-new-ai-attack/
- id: chinatalk
  title: 'How to Buy Cheap Claude Tokens in China: The Transfer Station Economy, Explained'
  url: https://www.chinatalk.media/p/how-to-buy-cheap-claude-tokens-in
- id: anthropic
  title: Detecting and preventing distillation attacks
  url: https://www.anthropic.com/news/detecting-and-preventing-distillation-attacks
- id: cisa
  title: China-Based Artificial Intelligence Companies Conducting Industrial-Scale Distillation Campaigns Against U.S. AI Companies
  url: https://www.cisa.gov/news-events/cybersecurity-advisories/aa26-251a
created-date: '2026-03-30'
modified-date: '2026-10-28'
platforms:
- Cyber
id: AML.T0008.005
maturity: Realized
uuid: 647ac4ac-b2bc-53f7-ab83-81f421a1f0b5
object-type: technique

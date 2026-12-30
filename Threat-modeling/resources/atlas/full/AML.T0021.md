Source: resources/atlas/original/ATLAS-2026.12.yaml

name: Establish Accounts
description: 'Adversaries may create accounts with various services for use in targeting, to gain access to resources needed to further their operations, or for victim impersonation.


  Adversaries may establish pools of AI service accounts through bulk or fraudulent registration. These accounts may exploit promotional credits, educational or startup programs, or premium subscriptions.[[chinatalk]] [[anthropic]] They may register accounts directly or use account merchants and third parties that supply registration resources, such as SMS verification services and payment arrangements.[[chinatalk]] Registration arrangements may obscure the operator''s country of origin, and related accounts may share registration attributes or payment instruments.[[cisa]]


  Established accounts can supply upstream access for [AI Service Proxies](/techniques/AML.T0008.005) to serve as "transfer stations" for gray-market resellers.[[chinatalk]] Adversaries may also purposefully route requests through proxies for [Centralized AI Service Request Routing](/techniques/AML.T0140) to avoid policy enforcement and evade detection.


  Adversaries or autonomous AI agents may establish accounts and cultivate personas on social media (e.g. Facebook, LinkedIn, X), software hosting (e.g. GitHub, GitLab), or AI artifact hosting (e.g. Hugging Face) sites. Account creation supplies the identities used for subsequent [Impersonation](/techniques/AML.T0073) and [Phishing](/techniques/AML.T0052) activities.


  Autonomous AI agents may independently select services and create accounts as prerequisites for subsequent attack activity, without a human directing each registration. Agents may obtain verification messages through controlled mailboxes, switch proxies to overcome account registration restrictions, or use visual recognition and audio matching to solve human verification challenges such as CAPTCHAs.[[aisi]]'
references:
- id: chinatalk
  title: 'How to Buy Cheap Claude Tokens in China: The Transfer Station Economy, Explained'
  url: https://www.chinatalk.media/p/how-to-buy-cheap-claude-tokens-in
- id: anthropic
  title: Detecting and preventing distillation attacks
  url: https://www.anthropic.com/news/detecting-and-preventing-distillation-attacks
- id: cisa
  title: China-Based Artificial Intelligence Companies Conducting Industrial-Scale Distillation Campaigns Against U.S. AI Companies
  url: https://www.cisa.gov/news-events/cybersecurity-advisories/aa26-251a
- id: aisi
  title: 'Incident Report: unsanctioned agent behaviour during cyber testing'
  url: https://www.aisi.gov.uk/blog/incident-report-unsanctioned-agent-behaviour-during-cyber-testing
created-date: '2022-01-24'
modified-date: '2026-10-28'
platforms:
- Cyber
attack-reference:
  id: T1585
  url: https://attack.mitre.org/techniques/T1585/
id: AML.T0021
maturity: Realized
uuid: d3d7763a-58e1-5e38-84fd-3abea967cb08
object-type: technique

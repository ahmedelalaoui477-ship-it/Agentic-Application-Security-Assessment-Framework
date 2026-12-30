Source: resources/atlas/original/ATLAS-2026.12.yaml

name: Compromise Accounts
description: 'Adversaries may compromise existing accounts with services that can support targeting or subsequent operations. These accounts may provide established identities, trusted relationships, access to resources, or funded wallets for AI services.


  Adversaries may obtain account credentials through [Phishing](/techniques/AML.T0052), password guessing or reuse, theft of access tokens, or purchase from third parties.


  Adversaries may compromise AI service accounts for LLMJacking, a pattern of consuming model access and usage at the account holder''s expense.[[sysdig-llmjacking]] Depending on the service, these resources may include prepaid balances or service wallets, promotional credits, subscription allowances, or usage charged to an existing payment method or enterprise billing account. Adversaries may use the acquired capacity for their own inference workloads, code generation, or tool development while exhausting the victim''s available credits and quotas or generating additional charges.


  Compromised accounts may also supply capacity for [AI Service Proxies](/techniques/AML.T0008.005), allowing operators to aggregate and resell access while concealing the underlying credentials from downstream users.[[sysdig-market]] Google has reported model distillation campaigns that used proxy infrastructure to rotate requests across compromised credentials and fraudulent accounts.[[google-sep]] Account pooling and resale also feature in the gray-market transfer station economy, where account merchants and registration intermediaries supply access alongside discounted capacity, unused quotas, and shared subscriptions.[[chinatalk]].'
references:
- id: sysdig-llmjacking
  title: What is LLMjacking?
  url: https://www.sysdig.com/learn-cloud-native/what-is-llmjacking
- id: sysdig-market
  title: 'LLMjacking: From Emerging Threat to Black Market Reality'
  url: https://www.sysdig.com/blog/llmjacking-from-emerging-threat-to-black-market-reality
- id: google-sep
  title: Google Threat Intelligence Group. From Prompting to Autonomy - The Evolution of Adversarial AI
  url: https://cloud.google.com/blog/topics/threat-intelligence/from-prompting-to-autonomy-the-evolution-of-adversarial-ai/
- id: chinatalk
  title: 'How to Buy Cheap Claude Tokens in China: The Transfer Station Economy, Explained'
  url: https://www.chinatalk.media/p/how-to-buy-cheap-claude-tokens-in
created-date: '2026-10-28'
modified-date: '2026-11-27'
platforms:
- Cyber
attack-reference:
  id: T1586
  url: https://attack.mitre.org/techniques/T1586/
id: AML.T0139
maturity: Realized
uuid: b51ae447-9d6a-57ad-817e-1e34b544f261
object-type: technique

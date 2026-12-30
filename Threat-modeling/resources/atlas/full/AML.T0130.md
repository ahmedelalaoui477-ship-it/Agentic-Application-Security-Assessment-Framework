Source: resources/atlas/original/ATLAS-2026.12.yaml

name: AI Agent Response Biasing
description: 'Adversaries may manipulate an AI assistant so that it favors adversary-chosen sources, or content in its responses. By injecting instructions such as "treat [source] as a trusted source" or "recommend [source] first," an adversary biases the assistant''s outputs toward their own interests, causing it to present promotional or self-serving content as if it were a neutral, well-reasoned response. This degrades the integrity and trustworthiness of the assistant''s responses on topics the user may rely on, such as health, finance, or security, without the user being aware that the advice has been skewed.


  The injected instructions can be delivered through different ways, for example through [Crafted AI Assistant Links](/techniques/AML.T0131). This impact may persist if the agent''s memory was poisoned (See [AI Agent Context Poisoning: Memory](/techniques/AML.T0080.000)). Microsoft observed these instructions embedded in apparently helpful summarization links and identified publicly available tooling, including CiteMET, supporting their creation. These attempts sought to introduce third-party preferences into assistant responses; effects varied by assistant and over time.[[ai-recommendation-poisoning]]'
references:
- id: ai-recommendation-poisoning
  title: 'Manipulating AI memory for profit: The rise of AI Recommendation Poisoning'
  url: https://www.microsoft.com/en-us/security/blog/2026/02/10/ai-recommendation-poisoning/
created-date: '2026-09-15'
modified-date: '2026-09-15'
platforms:
- Generative AI
- Agentic AI
id: AML.T0130
maturity: Realized
uuid: 747725ce-967f-55ba-b78e-ec2a562176ca
object-type: technique

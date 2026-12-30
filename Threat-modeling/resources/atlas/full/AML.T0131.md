Source: resources/atlas/original/ATLAS-2026.12.yaml

name: Crafted AI Assistant Links
description: 'Adversaries may craft links that open an AI assistant or agent with attacker-controlled input already supplied, so that opening the link initiates an interaction the adversary defines rather than one the target composed. Many AI assistants accept a prompt through URL parameters (for example `?q=` or `?prompt=`) that is automatically populated, and in some cases submitted, when the link is opened. By encoding a chosen prompt into such a link, an adversary can cause the target''s assistant to act on supplied instructions as soon as the link is opened.


  These links are frequently disguised as helpful actions, such as a "Summarize with AI" button or a share link, and distributed through web pages, emails, documents, or messages. Because the resulting interaction runs in the target''s own assistant session, a crafted link can drive a range of downstream impacts depending on the supplied instructions, such as exfiltrating data the assistant can access or biasing the assistant''s responses (see [AI Agent Response Biasing](/techniques/AML.T0130)).


  Microsoft identified CiteMET and AI Share URL Creator as tools supporting this pattern in its investigation of AI Recommendation Poisoning. The generated links supply instructions to the receiving assistant; execution, memory retention, and downstream effects depend on the assistant''s behavior and protections.[[ai-recommendation-poisoning]]'
references:
- id: ai-recommendation-poisoning
  title: 'Manipulating AI memory for profit: The rise of AI Recommendation Poisoning'
  url: https://www.microsoft.com/en-us/security/blog/2026/02/10/ai-recommendation-poisoning/
created-date: '2026-09-15'
modified-date: '2026-09-15'
platforms:
- Generative AI
- Agentic AI
id: AML.T0131
maturity: Realized
uuid: 509cf97c-489d-57a6-ad7e-b23471d36d72
object-type: technique

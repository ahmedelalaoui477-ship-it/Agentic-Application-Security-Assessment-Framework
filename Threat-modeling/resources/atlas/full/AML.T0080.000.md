Source: resources/atlas/original/ATLAS-2026.12.yaml

name: Memory
description: "Adversaries may manipulate the memory of a large language model (LLM) in order to persist changes to the LLM across future chat sessions. \n\nMemory is a common feature in LLMs that allows them to remember information across chat sessions by utilizing a user-specific database. Because the memory is controlled via normal conversations with the user (e.g. \"remember my preference for ...\") an adversary can inject memories via Direct or Indirect Prompt Injection. Memories may contain malicious instructions (e.g. instructions that leak private conversations) or may promote the adversary's hidden agenda (e.g. manipulating the user)."
references:
- id: ai-recommendation-poisoning
  title: 'Manipulating AI memory for profit: The rise of AI Recommendation Poisoning'
  url: https://www.microsoft.com/en-us/security/blog/2026/02/10/ai-recommendation-poisoning/
created-date: '2025-09-30'
modified-date: '2026-05-27'
platforms:
- Generative AI
- Agentic AI
id: AML.T0080.000
maturity: Realized
uuid: 3e837ada-a07a-5891-b801-0c75c0ffbe80
object-type: technique

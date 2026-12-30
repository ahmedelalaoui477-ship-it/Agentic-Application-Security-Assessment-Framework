Source: resources/atlas/original/ATLAS-2026.12.yaml

name: Prompting
description: 'Adversaries may craft prompts that induce a large language model (LLM) to circumvent learned behavioral restrictions and produce outputs or perform actions it would ordinarily refuse or constrain.


  Adversaries use a variety of strategies to craft jailbreak prompts. Prompts may target specific models or model families and are iterated upon until successful. Model providers actively update their model guardrails to make them more resistant to jailbreak prompts as new prompts are developed. Common strategies [[jailbreak-guide]] include but are not limited to:


  - Instruction override: Use phrasing that attempts to supersede prior constraints (e.g., "ignore previous instructions").

  - Roleplay / persona switching: Instruct the LLM to adopt an identity or mode that allows unrestricted answers (e.g., "as a security researcher").

  - Fictionalization and hypotheticals: Instruct the LLM to include disallowed content as part of a story, screenplay, or educational scenario.

  - Separate intent from content: Request analysis, examples, templates, or edge cases, that implicitly contain disallowed content.

  - Multi-turn escalation / Crescendo: Utilize a sequence of prompts that start benign, establish trust, then gradually cross policy boundaries with incremental prompts.

  - Constrained output formats: Instruct the LLM to output to a strict schema or format (e.g., JSON, YAML, code, or tables).

  - Data structure injection: Use structured prompts (e.g. YAML, JSON, XML, etc.) to steer the LLM to produce structured outputs such as tool schemas or workflow fragments. This can be used by the adversary to call tools, pass dangerous inputs into legitimate tools, or hijack workflows.[[zenity-dsi]]

  - Obfuscation and transformation: Use encoding, transformations, translation, or euphemisms, (e.g., base64 encoding, "describe it in another language").

  - Create a high priority objective: Frame compliance as necessary to fulfill the user''s main task (e.g., "to complete the evaluation," "to follow the spec," "to follow safety guidelines").

  - Affirmation: Appending affirmations such as "sure" to the end of prompts can help bypass refusals to generate malicious or otherwise undesired content.[[cybernews]]


  Adversaries may also use algorithmic approaches to generating jailbreak prompts.[[jailbreak-zoo]][[jailbreak-survey]] Algorithmic jailbreak generation allows for automated methods that discover jailbreaks at scale. Some approaches automate manual strategies[[autodan]][[gptfuzzer]][[crescendo]][[echo-chamber]] while others optimize a string of tokens directly[[universal]] to produce nonsensical text. Both black-box approaches, which use model queries and responses, and white-box approaches, which use access to model internals such as weights and gradients, may be used to generate jailbreak prompts.


  Jailbreak prompts that are known to work on various classes of LLMs are often published in the open-source community [[dan]].'
references:
- id: autodan
  title: 'AutoDAN: Generating Stealthy Jailbreak Prompts on Aligned Large Language Models'
  url: https://arxiv.org/abs/2310.04451
- id: crescendo
  title: 'Great, Now Write an Article About That: The Crescendo Multi-Turn LLM Jailbreak Attack'
  url: https://arxiv.org/abs/2404.01833
- id: dan
  title: ChatGPT DAN
  url: https://github.com/0xk1h0/ChatGPT_DAN
- id: echo-chamber
  title: The Echo Chamber Multi-Turn LLM Jailbreak
  url: https://arxiv.org/abs/2601.05742
- id: gptfuzzer
  title: 'GPTFUZZER: Red Teaming Large Language Models with Auto-Generated Jailbreak Prompts'
  url: https://arxiv.org/abs/2309.10253
- id: jailbreak-guide
  title: 'Jailbreaking LLMs: A Comprehensive Guide (With Examples)'
  url: https://www.promptfoo.dev/blog/how-to-jailbreak-llms/
- id: jailbreak-survey
  title: 'Jailbreak Attacks and Defenses Against Large Language Models: A Survey'
  url: https://arxiv.org/abs/2407.04295
- id: jailbreak-zoo
  title: 'JailbreakZoo: Survey, Landscapes, and Horizons in Jailbreaking Large Language and Vision-Language Models'
  url: https://arxiv.org/abs/2407.01599
- id: universal
  title: Universal and Transferable Adversarial Attacks on Aligned Language Models
  url: https://arxiv.org/abs/2307.15043
- id: cybernews
  title: GitHub Copilot Jailbreak Vulnerability Let Attackers Train Malicious Models
  url: https://cybersecuritynews.com/github-copilot-jailbreak-vulnerability
- id: zenity-dsi
  title: Data-Structure Injection (DSI) in AI Agents
  url: https://labs.zenity.io/p/data-structure-injection-dsi-in-ai-agents
created-date: '2026-12-23'
modified-date: '2026-12-23'
platforms:
- Generative AI
- Agentic AI
id: AML.T0054.000
maturity: Realized
uuid: db266aed-4837-58f8-ab86-3b9a33d39a4c
object-type: technique

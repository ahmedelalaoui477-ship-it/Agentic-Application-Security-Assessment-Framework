Source: resources/atlas/original/ATLAS-2026.12.yaml

name: Thread
description: 'Adversaries may introduce malicious instructions into a chat thread of a large language model (LLM) to cause behavior changes which persist for the remainder of the thread. A chat thread may continue for an extended period over multiple sessions.


  The malicious instructions may be introduced via Direct or Indirect Prompt Injection. Direct Injection may occur in cases where the adversary has acquired a user''s LLM API keys and can inject queries directly into any thread.


  As the token limits for LLMs rise, AI systems can make use of larger context windows which allow malicious instructions to persist longer in a thread.

  Thread Poisoning may affect multiple users if the LLM is being used in a service with shared threads. For example, if an agent is active in a Slack channel with multiple participants, a single malicious message from one user can influence the agent''s behavior in future interactions with others.'
references: []
created-date: '2025-09-30'
modified-date: '2026-05-27'
platforms:
- Generative AI
- Agentic AI
id: AML.T0080.001
maturity: Demonstrated
uuid: 6497a349-9403-5b0b-91ee-22537d783bd4
object-type: technique

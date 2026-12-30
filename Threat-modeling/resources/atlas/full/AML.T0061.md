Source: resources/atlas/original/ATLAS-2026.12.yaml

name: LLM Prompt Self-Replication
description: 'Adversaries may introduce a prompt designed to replicate itself in a large language model''s (LLM) output. The reproduced instructions may appear in generated messages, documents, source-code, files, or other artifacts. The prompt may direct the AI system to copy the instructions themselves or reproduce enclosing content that contains them. The self-replication instructions may be paired with additional malicious objectives, such as collecting sensitive information, modifying files, or invoking tools on the adversary''s behalf.


  Self-replicating prompts can persist in artifacts on the victim system. When retrieved and ingested by another LLM, the adversary''s instructions are re-introduced, potentially long after the original interaction has ended. These retained copies may allow the adversary''s influence to survive removal of the original malicious prompt payload without requiring the adversary to deliver it again.


  Adversaries may deliver self-replicating prompts via [LLM Prompt Injection](/techniques/AML.T0051). Replicated instructions may support [LLM Prompt Propagation](/techniques/AML.T0143) when the generated content is passed to and ingested by other AI systems or components. The payload may also include instructions to bypass model safeguards through [LLM Jailbreak](/techniques/AML.T0054) or pursue objectives such as [Exfiltration](/tactics/AML.TA0010).'
references:
- id: openai-self-replication
  title: Self-replicating prompt injections exist
  url: https://alignment.openai.com/misalignment-reports/self-replicating-prompt-injections-exist/
- id: morris-ii
  title: 'Here Comes The AI Worm: Unleashing Zero-click Worms that Target GenAI-Powered Applications'
  url: https://arxiv.org/abs/2403.02817
created-date: '2025-03-12'
modified-date: '2026-10-28'
platforms:
- Generative AI
- Agentic AI
id: AML.T0061
maturity: Demonstrated
uuid: 7c3e684b-70cd-53e8-b50b-5dfae6d4b4f7
object-type: technique

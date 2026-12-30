Source: resources/atlas/original/ATLAS-2026.12.yaml

name: Manipulate AI Model Artifact
description: 'Adversaries may directly modify a stored AI model artifact or its bundled components to change the behavior of an AI system that loads it. Targeted components may include model parameters, computational graphs, or input/output processing components, such as tokenizers and prompt-construction templates. The modifications become effective when compatible software loads or interprets the altered components.


  Manipulated artifacts may retain expected behavior for ordinary inputs while producing adversary-selected results under particular conditions. Adversaries may alter artifacts in an accessible repository or deployment location, or prepare modified artifacts for introduction through [Supply Chain Compromise](/techniques/AML.T0010).'
references:
- id: refusal-direction
  title: Refusal in Language Models Is Mediated by a Single Direction
  url: https://arxiv.org/abs/2406.11717
- id: deeppayload
  title: 'DeepPayload: Black-box Backdoor Attack on Deep Learning Models through Neural Payload Injection'
  url: https://arxiv.org/abs/2101.06896
- id: tokenizer-tampering
  title: Tokenizer Tampering
  url: https://www.hiddenlayer.com/research/tokenizer-tampering
- id: chat-template-backdoors
  title: Inference-Time Backdoors via Hidden Instructions in LLM Chat Templates
  url: https://arxiv.org/abs/2602.04653v1
created-date: '2021-05-13'
modified-date: '2026-11-27'
platforms:
- Predictive AI
- Generative AI
- Agentic AI
id: AML.T0018
maturity: Realized
uuid: 0bbf1c2c-1dd0-5376-8119-1ee01b910f69
object-type: technique

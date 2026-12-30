Source: resources/atlas/original/ATLAS-2026.12.yaml

name: Manipulate AI Model at Runtime
description: 'Adversaries may directly alter an AI model''s loaded parameters, intermediate computational state, or execution logic to change its behavior during inference. With access to the execution environment, adversaries may write to model data in CPU or GPU memory or introduce code that modifies values during execution. These modifications may change the running model''s behavior while leaving stored model artifacts unchanged.


  Software-based manipulation may include editing loaded parameter tensors or installing runtime hooks that intercept and modify intermediate values. An intervention may change the model for subsequent requests or apply modifications repeatedly during each inference operation. Researchers demonstrated inference-time activation interventions that suppress or induce refusal behavior, as well as malicious steering vectors that redirect model behavior.[[refusal-direction]][[trojan-activation]]


  Adversaries may also exploit hardware vulnerabilities to corrupt model state in memory. Adversaries may induce bit flips in memory containing model weights[[gpuhammer]] or use malicious accelerator logic to substitute selected parameters as they are processed[[evil-from-within]].


  The effect may continue while altered state remains in use or while an intervention is reapplied during execution. Stored model files may remain unchanged, and the duration of the effect depends on how the affected state is restored, recomputed, or reloaded.'
references:
- id: evil-from-within
  title: 'Evil from Within: Machine Learning Backdoors through Hardware Trojans'
  url: https://arxiv.org/abs/2304.08411
- id: live-trojan
  title: Live Trojan Attacks on Deep Neural Networks
  url: https://openaccess.thecvf.com/content_CVPRW_2020/html/w47/Costales_Live_Trojan_Attacks_on_Deep_Neural_Networks_CVPRW_2020_paper.html
- id: trojan-activation
  title: 'Trojan Activation Attack: Red-Teaming Large Language Models using Activation Steering for Safety-Alignment'
  url: https://arxiv.org/abs/2311.09433
- id: refusal-direction
  title: Refusal in Language Models Is Mediated by a Single Direction
  url: https://arxiv.org/html/2406.11717v3
- id: gpu-weight-tampering
  title: 'Hands Off: Detecting Model Weight Tampering'
  url: https://stealthium.io/blog/hands-off-detecting-model-weight-tampering
- id: gpuhammer
  title: 'GPUHammer: Rowhammer Attacks on GPU Memories are Practical'
  url: https://www.gpuhammer.com/
created-date: '2026-11-27'
modified-date: '2026-11-27'
platforms:
- Predictive AI
- Generative AI
- Agentic AI
id: AML.T0149
maturity: Demonstrated
uuid: db1d7cd5-1376-5297-9f0c-54ed818f4855
object-type: technique

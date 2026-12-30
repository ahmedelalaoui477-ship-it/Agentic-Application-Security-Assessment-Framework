Source: resources/atlas/original/ATLAS-2026.12.yaml

name: Training Process Tampering
description: 'Adversaries may manipulate the operations or configuration governing model training to cause the model to learn malicious behavior or degrade its performance. They may alter training objectives, loss computation, data transformations, or the selection and ordering of training examples. Control over these operations allows adversaries to influence parameter updates even when the underlying dataset remains unchanged.


  Manipulation may be introduced through training code, dependencies, or configuration used by a training pipeline. Researchers have demonstrated backdoor insertion through compromised loss computation[[blind-backdoors]] and malicious learning outcomes through reordered examples and batches[[data-ordering]]. Adversaries may also alter the operations available to automated architecture-search algorithms, causing the search process to produce poorly performing models.[[search-space-poisoning]]'
references:
- id: search-space-poisoning
  title: Poisoning the Search Space in Neural Architecture Search
  url: https://arxiv.org/abs/2106.14406
- id: blind-backdoors
  title: Blind Backdoors in Deep Learning Models
  url: https://arxiv.org/abs/2005.03823
- id: data-ordering
  title: Manipulating SGD with Data Ordering Attacks
  url: https://arxiv.org/abs/2104.09667
created-date: '2026-11-27'
modified-date: '2026-11-27'
platforms:
- Predictive AI
- Generative AI
- Agentic AI
id: AML.T0147.001
maturity: Feasible
uuid: cb67e9b3-41c5-53ec-9a8d-93a6ad5b8062
object-type: technique

Source: resources/atlas/original/ATLAS-2026.12.yaml

name: Recover AI Model Internals
description: 'Adversaries may infer or recover non-public AI model internals through analysis of model behavior or exposed information. Targets may include architecture, layer dimensions, hyperparameters, decision-tree structure, projection matrices, or numerical parameters.


  Methods may use strategically selected queries, equation solving, numerical reconstruction, or statistical identification. Recovery may be partial, approximate, or exact.'
references:
- id: stealing-ml
  title: Stealing Machine Learning Models via Prediction APIs
  url: https://arxiv.org/abs/1609.02943
- id: high-fidelity-extraction
  title: High Accuracy and High Fidelity Extraction of Neural Networks
  url: https://arxiv.org/abs/1909.01838
- id: production-language-model
  title: Stealing Part of a Production Language Model
  url: https://arxiv.org/abs/2403.06634
created-date: '2026-10-28'
modified-date: '2026-11-27'
platforms:
- Predictive AI
- Generative AI
id: AML.T0144
maturity: Feasible
uuid: a9870fab-e501-58c5-9f77-67be1e68fe4d
object-type: technique

Source: resources/atlas/original/ATLAS-2026.12.yaml

name: Model Update Poisoning
description: 'Adversaries may submit malicious model parameters or parameter updates to a collaborative learning process to influence the resulting shared model. They may control one or more participating clients and construct contributions that introduce backdoors or otherwise redirect the aggregated model''s behavior.


  In federated learning, adversaries may train a malicious local model and manipulate the update submitted to the aggregation service. Scaling the contribution can increase its influence on the shared model, while incorporating evasion objectives into local training can make the submitted update resemble expected contributions. The malicious behavior may consequently reach participants that did not train on the adversary''s local data.'
references:
- id: federated-backdoors
  title: How To Backdoor Federated Learning
  url: https://arxiv.org/abs/1807.00459
created-date: '2026-11-27'
modified-date: '2026-11-27'
platforms:
- Predictive AI
- Generative AI
- Agentic AI
id: AML.T0147.002
maturity: Feasible
uuid: e6be0a02-42c0-5e97-90a0-19ac68fb6f3f
object-type: technique

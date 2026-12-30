Source: resources/atlas/original/ATLAS-2026.12.yaml

name: Training on Poisoned Data
description: 'An AI model may be trained or finetuned using poisoned data to introduce adversary-selected behavior. Adversaries may perform the training themselves or cause a victim''s training pipeline to incorporate poisoned data. Data samples, annotations, or feedback are crafted to influence the resulting model. Training may produce a complete model or a component intended for incorporation into another model.


  Training on poisoned data may introduce targeted errors, suppress safety responses, or establish backdoors activated by particular inputs. These effects may include trigger-based misclassification in predictive models and conditional malicious behavior in language models learned during pretraining or fine-tuning.[[badnets]][[small-samples-poison]][[sleeper-agents]] The learned behavior may persist through subsequent training on clean data or safety-focused fine-tuning.[[sleeper-agents]]


  Adversaries may prepare the training material through [Training Data Poisoning](/techniques/AML.T0020) before performing training or introducing the material into a victim''s learning process. An otherwise legitimate training run may then incorporate the adversary-selected behavior into the resulting model.'
references:
- id: badnets
  title: 'BadNets: Identifying Vulnerabilities in the Machine Learning Model Supply Chain'
  url: https://arxiv.org/abs/1708.06733
- id: small-samples-poison
  title: Poisoning Attacks on LLMs Require a Near-constant Number of Poison Samples
  url: https://arxiv.org/abs/2510.07192
- id: sleeper-agents
  title: 'Sleeper Agents: Training Deceptive LLMs that Persist Through Safety Training'
  url: https://arxiv.org/abs/2401.05566
created-date: '2026-11-27'
modified-date: '2026-11-27'
platforms:
- Predictive AI
- Generative AI
- Agentic AI
id: AML.T0147.000
maturity: Realized
uuid: aeba1e9f-21e2-5212-bdf8-6c3b205041a9
object-type: technique

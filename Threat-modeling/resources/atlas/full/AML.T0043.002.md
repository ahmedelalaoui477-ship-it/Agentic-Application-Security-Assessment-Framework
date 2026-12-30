Source: resources/atlas/original/ATLAS-2026.12.yaml

name: Transfer-Based Crafting
description: 'Adversaries may develop adversarial inputs against one or more surrogate models for use against a different target model. Inputs that produce an adversarial effect in a surrogate may produce a similar effect in the target.[[nist-adversarial-ml]][[intriguing-properties]]


  Surrogates may be obtained through [Acquire Public AI Artifacts](/techniques/AML.T0002) or developed through [Replicate AI Model Behavior](/techniques/AML.T0005). Adversaries may train a substitute using outputs collected from the target, or use an available model that approximates the task or behavior relevant to the attack.[[practical-black-box]][[nist-adversarial-ml]]


  Adversaries may use [Gradient-Based Optimization](/techniques/AML.T0043.000) against surrogate models to produce candidate inputs. Transfer depends on the models, the attack objective, and how inputs are represented and processed. Effectiveness against a surrogate provides a basis for testing against the target, rather than confirmation of success.[[practical-black-box]]


  Crafting can proceed without target queries when suitable surrogates are already available. Where target interaction is possible, adversaries may [Verify Attack](/techniques/AML.T0042) and use the resulting feedback to revise their surrogates or refine candidate inputs through [Query-Based Optimization](/techniques/AML.T0043.001).'
references:
- id: nist-adversarial-ml
  title: 'Adversarial Machine Learning: A Taxonomy and Terminology of Attacks and Mitigations - NIST AI 100-2e2025'
  url: https://csrc.nist.gov/pubs/ai/100/2/e2025/final
- id: intriguing-properties
  title: Intriguing properties of neural networks
  url: https://arxiv.org/abs/1312.6199
- id: practical-black-box
  title: Practical Black-Box Attacks against Machine Learning
  url: https://arxiv.org/abs/1602.02697
- id: realizable-malware
  title: Realizable Universal Adversarial Perturbations for Malware
  url: https://arxiv.org/html/2102.06747v2
created-date: '2021-05-13'
modified-date: '2026-12-23'
platforms:
- Predictive AI
id: AML.T0043.002
maturity: Demonstrated
uuid: 079c33e1-722c-58ad-983d-1bcd94a35c7b
object-type: technique

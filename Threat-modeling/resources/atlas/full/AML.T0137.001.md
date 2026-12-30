Source: resources/atlas/original/ATLAS-2026.12.yaml

name: Infer Properties
description: 'Adversaries may infer sensitive global properties of the data used to train an AI model. Properties may include dataset provenance, population composition, relative class proportions, domain coverage, collection period, or the presence of a category or group.


  The adversary may compare output distributions, fit analytical or learned estimators, use auxiliary datasets, or contrast models trained with different known properties. The target is a property of the training data rather than membership of an individual record.


  Inferred properties of the training dataset may help adversaries identify a model''s likely origin, distinguish between candidate models, identify underrepresented populations or domains, and tailor subsequent attacks to suspected weaknesses.'
references:
- id: nist-advml-taxonomy
  title: 'Adversarial Machine Learning: A Taxonomy and Terminology of Attacks and Mitigations'
  url: https://csrc.nist.gov/pubs/ai/100/2/e2025/final
created-date: '2026-10-28'
modified-date: '2026-11-27'
platforms:
- Predictive AI
- Generative AI
- Agentic AI
id: AML.T0137.001
maturity: Feasible
uuid: 098c63fa-3e8e-5caf-a245-90376817eb7c
object-type: technique

Source: resources/atlas/original/ATLAS-2026.12.yaml

name: Infer Membership
description: 'Adversaries may infer whether a particular data sample was included in an AI model''s training dataset. Samples may include records, text passages, images, or audio samples. Establishing membership may reveal sensitive associations, participation in a private dataset, or use of proprietary information.


  Membership inference is a data privacy concern because identifying a sample''s inclusion may reveal sensitive associations or participation in a private dataset, even without recovering the underlying data.


  Methods may analyze prediction scores, token probabilities, loss values, generated responses, or other differences in model behavior. Adversaries may use statistical tests, shadow models, or auxiliary datasets to distinguish likely training members from nonmembers.'
references:
- id: membership-inference
  title: Membership Inference Attacks against Machine Learning Models
  url: https://arxiv.org/abs/1610.05820
- id: nist-advml-taxonomy
  title: 'Adversarial Machine Learning: A Taxonomy and Terminology of Attacks and Mitigations'
  url: https://csrc.nist.gov/pubs/ai/100/2/e2025/final
- id: owasp-membership-inference
  title: ML04:2023 Membership Inference Attack
  url: https://mltop10.info/ML04_2023-Membership_Inference_Attack.html
created-date: '2026-10-28'
modified-date: '2026-10-28'
platforms:
- Predictive AI
- Generative AI
- Agentic AI
id: AML.T0137.000
maturity: Feasible
uuid: 28d42bb9-e0f6-52cf-87d4-3fffb7e01967
object-type: technique

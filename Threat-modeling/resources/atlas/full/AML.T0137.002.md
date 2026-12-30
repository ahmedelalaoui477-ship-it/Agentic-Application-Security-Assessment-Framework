Source: resources/atlas/original/ATLAS-2026.12.yaml

name: Invert AI Model
description: 'Adversaries may infer sensitive aggregate attributes or reconstruct representative examples of data used to train or fine-tune a target AI model by analyzing its behavior, outputs, or exposed representations. Reconstructed information may reveal characteristics of individuals, records, or classes represented in the training data without reproducing a particular training example.


  Methods may optimize candidate inputs, combine known attributes with model-derived signals, or use learned inversion models. Useful observations may include prediction scores, probabilities, embeddings, or gradients where exposed.


  Results may include inferred sensitive attributes, approximate reconstructions, or representative examples associated with a target identity or class. Such results do not by themselves establish that a reconstructed example was present in the training dataset.'
references:
- id: model-inversion-survey
  title: 'Model Inversion Attacks: A Survey of Approaches and Countermeasures'
  url: https://arxiv.org/abs/2411.10023
- id: nist-advml-taxonomy
  title: 'Adversarial Machine Learning: A Taxonomy and Terminology of Attacks and Mitigations'
  url: https://csrc.nist.gov/pubs/ai/100/2/e2025/final
- id: owasp-model-inversion
  title: ML03:2023 Model Inversion Attack
  url: https://mltop10.info/ML03_2023-Model_Inversion_Attack.html
created-date: '2026-10-28'
modified-date: '2026-10-28'
platforms:
- Predictive AI
id: AML.T0137.002
maturity: Feasible
uuid: 15afb809-4982-5519-8e2c-c853560e7f5b
object-type: technique

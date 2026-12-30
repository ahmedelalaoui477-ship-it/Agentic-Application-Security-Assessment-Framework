Source: resources/atlas/original/ATLAS-2026.12.yaml

name: Query-Based Optimization
description: 'Adversaries may iteratively modify inputs using feedback obtained by submitting candidates to a target AI model or application. They use observed responses to select or refine inputs that advance an adversarial objective without requiring access to the model''s internal parameters.[[nist-adversarial-ml]]


  The available feedback determines how adversaries evaluate candidate inputs:

  - Scores: Confidence values, probabilities, or other numerical outputs provide information about how changes affect the model''s response.[[square-attack]]

  - Decisions: Predicted labels allow adversaries to search for inputs that cross a decision boundary.[[hopskipjump]] Observable acceptance and rejection outcomes can also guide searches against an application.[[real-attackers]]

  - Operational measurements: Response latency or exposed resource measurements may provide feedback on an input''s processing cost.[[sponge-examples]]


  Adversaries may use gradient estimation from observed responses, randomized search, or evolutionary methods to refine candidates. Their ability to find effective inputs depends on the feedback exposed, input constraints, query budget, and consistency of the observed responses.[[square-attack]][[hopskipjump]][[sponge-examples]]


  Feedback may be obtained through [AI Model Inference API Access](/techniques/AML.T0040) or interaction with an [AI-Enabled Product or Service](/techniques/AML.T0047). Repeated queries can expose the crafting process to monitoring and access restrictions. Application responses may reflect preprocessing, multiple models, or other controls rather than the target model alone.[[real-attackers]]'
references:
- id: nist-adversarial-ml
  title: 'Adversarial Machine Learning: A Taxonomy and Terminology of Attacks and Mitigations - NIST AI 100-2e2025'
  url: https://csrc.nist.gov/pubs/ai/100/2/e2025/final
- id: square-attack
  title: 'Square Attack: a query-efficient black-box adversarial attack via random search'
  url: https://arxiv.org/abs/1912.00049
- id: hopskipjump
  title: 'HopSkipJumpAttack: A Query-Efficient Decision-Based Attack'
  url: https://arxiv.org/abs/1904.02144
- id: real-attackers
  title: '"Real Attackers Don''t Compute Gradients": Bridging the Gap Between Adversarial ML Research and Practice'
  url: https://arxiv.org/html/2212.14315v1
- id: sponge-examples
  title: 'Sponge Examples: Energy-Latency Attacks on Neural Networks'
  url: https://arxiv.org/html/2006.03463v2
created-date: '2021-05-13'
modified-date: '2026-12-23'
platforms:
- Predictive AI
id: AML.T0043.001
maturity: Demonstrated
uuid: cf1f989f-9b4e-5dae-aaf8-719e71b2fb8b
object-type: technique

Source: resources/atlas/original/ATLAS-2026.12.yaml

name: Gradient-Based Optimization
description: 'Adversaries may use gradients computed through an accessible AI model to optimize inference inputs for an adversarial objective. These gradients guide input changes toward the desired outcome.[[explaining-adversarial-examples]]


  Optimization may use gradients computed from model outputs or intermediate activations. Adversaries may constrain changes to selected input features, limit their magnitude, or use transformations that preserve the input''s required functionality. For discrete inputs such as executable files, changes proposed in the model''s feature representation must correspond to valid modifications to the underlying artifact.[[realizable-malware]]


  Adversaries may account for preprocessing, randomized operations, and anticipated deployment conditions during optimization. They may optimize across multiple transformations to improve physical robustness or adapt optimization to operations that obscure gradients or prevent their direct computation.[[robust-examples]][[obfuscated-gradients]]


  [Full AI Model Access](/techniques/AML.T0044) can enable optimization against the target model, but adversaries may need to first [Transform AI Model for Attack Development](/techniques/AML.T0146) to convert the model to a form suitable for gradient computation. When adversaries optimize against a surrogate for use against another model, the resulting inputs may support [Transfer-Based Crafting](/techniques/AML.T0043.002). Adversaries may use [Verify Attack](/techniques/AML.T0042) to assess whether inputs developed against an accessible model remain effective in the deployed system.'
references:
- id: explaining-adversarial-examples
  title: Explaining and Harnessing Adversarial Examples
  url: https://arxiv.org/abs/1412.6572
- id: realizable-malware
  title: Realizable Universal Adversarial Perturbations for Malware
  url: https://arxiv.org/html/2102.06747v2
- id: robust-examples
  title: Synthesizing Robust Adversarial Examples
  url: https://arxiv.org/abs/1707.07397
- id: obfuscated-gradients
  title: 'Obfuscated Gradients Give a False Sense of Security: Circumventing Defenses to Adversarial Examples'
  url: https://arxiv.org/abs/1802.00420
created-date: '2021-05-13'
modified-date: '2026-12-23'
platforms:
- Predictive AI
id: AML.T0043.000
maturity: Demonstrated
uuid: 5f8f898d-1e29-52a7-bf95-2d420313aee8
object-type: technique

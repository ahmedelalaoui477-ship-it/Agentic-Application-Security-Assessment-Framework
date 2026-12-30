Source: resources/atlas/original/ATLAS-2026.12.yaml

name: Craft Adversarial Data
description: 'Adversaries may create or modify inference inputs to a predictive AI model to induce incorrect predictions, evade detection, or increase inference resource consumption. They may seek a specific incorrect prediction or cause prediction errors more generally. Crafting methods depend on the adversary''s knowledge of the model, available feedback, and control over inference inputs.[[nist-adversarial-ml]]


  Adversarial data may include images, audio, text, executable files, or other input types processed by the target model. Modifications may involve small numerical perturbations, visible patches, changes to content or layout, or additions and substitutions that alter the features extracted by the model.[[intriguing-properties]][[adversarial-patch]][[unrestricted-attack]] Adversaries may constrain these changes to preserve human-recognizable content, retain executable functionality, or keep inputs valid for the application.[[intriguing-properties]][[realizable-malware]]


  Adversaries may craft an input for a particular sample or develop reusable perturbations that can be applied to multiple inputs.[[universal-perturbations]] For physical deployment, they may optimize across anticipated changes in viewpoint, scale, and noise to help preserve an input''s effect when it is printed, photographed, or otherwise presented in the physical environment.[[adversarial-patch]][[robust-examples]] Physical delivery may involve acquiring [Physical Countermeasures](/techniques/AML.T0008.003) and obtaining [Physical Environment Access](/techniques/AML.T0041).


  Crafting methods include [Gradient-Based Optimization](/techniques/AML.T0043.000) using gradients computed through an accessible model, [Query-Based Optimization](/techniques/AML.T0043.001) using feedback from the target, [Transfer-Based Crafting](/techniques/AML.T0043.002) using surrogate models, and [Heuristic-Based Modification](/techniques/AML.T0043.003) using domain knowledge or predefined transformations. Adversaries may combine methods, such as refining a transferred input using feedback from the target. Where a model contains an implanted backdoor, adversaries may [Craft Backdoor-Trigger Inputs](/techniques/AML.T0043.004) that satisfy its trigger condition.


  Adversaries may [Verify Attack](/techniques/AML.T0042) against the deployed system to assess whether crafted inputs retain their effect after preprocessing and other application controls. Successful manipulation of an individual model may still be blocked by another component of the system.[[real-attackers]] Crafted inputs may subsequently support [Evade AI Model](/techniques/AML.T0015), [Erode AI Model Integrity](/techniques/AML.T0031), or [Resource-Intensive Queries](/techniques/AML.T0034.001).


  For crafting instructions intended to redirect a language model''s responses or actions, see [LLM Prompt Crafting](/techniques/AML.T0065).'
references:
- id: nist-adversarial-ml
  title: 'Adversarial Machine Learning: A Taxonomy and Terminology of Attacks and Mitigations - NIST AI 100-2e2025'
  url: https://csrc.nist.gov/pubs/ai/100/2/e2025/final
- id: intriguing-properties
  title: Intriguing properties of neural networks
  url: https://arxiv.org/abs/1312.6199
- id: adversarial-patch
  title: Adversarial Patch
  url: https://arxiv.org/abs/1712.09665
- id: robust-examples
  title: Synthesizing Robust Adversarial Examples
  url: https://arxiv.org/abs/1707.07397
- id: realizable-malware
  title: Realizable Universal Adversarial Perturbations for Malware
  url: https://arxiv.org/html/2102.06747v2
- id: unrestricted-attack
  title: Content-based Unrestricted Adversarial Attack
  url: https://proceedings.neurips.cc/paper_files/paper/2023/hash/a24cd16bc361afa78e57d31d34f3d936-Abstract-Conference.html
- id: real-attackers
  title: '"Real Attackers Don''t Compute Gradients": Bridging the Gap Between Adversarial ML Research and Practice'
  url: https://arxiv.org/html/2212.14315v1
- id: universal-perturbations
  title: Universal adversarial perturbations
  url: https://arxiv.org/abs/1610.08401
- id: owasp-input-manip
  title: OWASP - ML01:2023 Input Manipulation Attack
  url: https://owasp.github.io/www-project-machine-learning-security-top-10/docs/ML01_2023-Input_Manipulation_Attack.html
created-date: '2021-05-13'
modified-date: '2026-12-23'
platforms:
- Predictive AI
id: AML.T0043
maturity: Realized
uuid: c9122fef-2e35-5d75-9e0a-6ae552ee208f
object-type: technique

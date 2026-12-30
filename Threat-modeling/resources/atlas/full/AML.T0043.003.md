Source: resources/atlas/original/ATLAS-2026.12.yaml

name: Heuristic-Based Modification
description: 'Adversaries may modify inputs using domain knowledge, predefined rules, or randomly selected transformations to interfere with an AI model''s predictions. They may target features they believe the model uses and apply modifications manually or through scripts and other tools.


  Transformations may remove, replace, obscure, or add features while preserving the input''s operational purpose. Examples include cropping, stretching, masking, or blurring logos on phishing pages[[real-attackers]], and substituting executable instructions with logically equivalent alternatives[[metame]]. These changes can alter the features processed by the model while retaining content useful to the adversary.


  Adversaries may apply individual transformations or sequences of transformations across multiple inputs. They may use trial and error and [Verify Attack](/techniques/AML.T0042) to assess candidate inputs. When target feedback drives an algorithmic process for selecting and refining candidates, the activity may also involve [Query-Based Optimization](/techniques/AML.T0043.001).'
references:
- id: metame
  title: metame GitHub Repository
  url: https://github.com/a0rtega/metame
- id: real-attackers
  title: '"Real Attackers Don''t Compute Gradients": Bridging the Gap Between Adversarial ML Research and Practice'
  url: https://arxiv.org/html/2212.14315v1
- id: realizable-malware
  title: Realizable Universal Adversarial Perturbations for Malware
  url: https://arxiv.org/html/2102.06747v2
created-date: '2021-05-13'
modified-date: '2026-12-23'
platforms:
- Predictive AI
id: AML.T0043.003
maturity: Realized
uuid: d7874f78-a3bf-52a2-9add-428d6801be62
object-type: technique

Source: resources/atlas/original/ATLAS-2026.12.yaml

name: Craft Backdoor-Trigger Inputs
description: 'Adversaries may construct or modify inference inputs to satisfy the trigger conditions of a previously implanted AI model backdoor and induce an adversary-selected prediction or behavior when the compromised model processes them.


  The required modifications depend on how the backdoor recognizes its trigger. Adversaries may add a visual pattern or specific text, or transform an input to express a property such as a particular linguistic style. A trigger may be a fixed pattern reused across inputs or a property expressed differently in each input. These changes may be visible, subtle, or difficult for a human reviewer to recognize.[[deep-payload]][[linguistic-backdoor]]


  The associated backdoor may be established through [Training Data Poisoning](/techniques/AML.T0020), [Poison AI Model](/techniques/AML.T0147), or [Manipulate AI Model Artifact](/techniques/AML.T0018). Adversaries may subsequently [Verify Attack](/techniques/AML.T0042) to assess whether prepared inputs activate the intended behavior under the target''s processing and delivery conditions.'
references:
- id: linguistic-backdoor
  title: Hidden Trigger Backdoor Attack on NLP Models via Linguistic Style Manipulation
  url: https://www.usenix.org/conference/usenixsecurity22/presentation/pan-hidden
- id: deep-payload
  title: 'DeepPayload: Black-box Backdoor Attack on Deep Learning Models through Neural Payload Injection'
  url: https://arxiv.org/abs/2101.06896
created-date: '2021-05-13'
modified-date: '2026-12-23'
platforms:
- Predictive AI
id: AML.T0043.004
maturity: Demonstrated
uuid: e9e0c817-539a-5977-9238-ad88d7e301a6
object-type: technique

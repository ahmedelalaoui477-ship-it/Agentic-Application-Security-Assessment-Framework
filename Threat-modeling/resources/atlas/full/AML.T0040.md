Source: resources/atlas/original/ATLAS-2026.12.yaml

name: AI Model Inference API Access
description: 'Adversaries may gain access to a model via legitimate access to the inference API.

  Inference API access can be a source of information to the adversary ([Discover AI Model Ontology](/techniques/AML.T0013), [Discover AI Model Family](/techniques/AML.T0014)), a means of staging the attack ([Verify Attack](/techniques/AML.T0042), [Craft Adversarial Data](/techniques/AML.T0043)), or for introducing data to the target system for Impact ([Evade AI Model](/techniques/AML.T0015), [Erode AI Model Integrity](/techniques/AML.T0031)).


  Many systems rely on the same models provided via an inference API, which means they share the same vulnerabilities. This is especially true of foundation models which are prohibitively resource intensive to train. Adversaries may use their access to model APIs to identify vulnerabilities such as jailbreaks or hallucinations and then target applications that use the same models.'
references: []
created-date: '2021-05-13'
modified-date: '2026-05-27'
platforms:
- Predictive AI
- Generative AI
- Agentic AI
id: AML.T0040
maturity: Realized
uuid: 5ac1f849-523e-51bf-a1e9-1a97ab91cc91
object-type: technique

Source: resources/atlas/original/ATLAS-2026.12.yaml

name: Discover AI Model Outputs
description: 'Adversaries may discover what information an AI model or service exposes through its outputs. They may investigate both the intended responses and additional model-generated information exposed through the surrounding application. Relevant outputs may include predictions, scores, rankings, representations, generated content, reasoning, explanations, or evaluation results.


  Adversaries may inspect responses and related records and submit targeted inputs to determine what information is available, how it relates to the inputs, and what it reveals about the model''s behavior. These observations may help identify useful signals for subsequent collection and exploitation.


  Identified outputs may guide collection of [Outputs from AI Models](/techniques/AML.T0135) or [Training Data Information from AI Models](/techniques/AML.T0137), support [Recover AI Model Internals](/techniques/AML.T0144), or be used to [Replicate AI Model Behavior](/techniques/AML.T0005).'
references: []
created-date: '2025-03-12'
modified-date: '2026-10-28'
platforms:
- Predictive AI
- Generative AI
- Agentic AI
id: AML.T0063
maturity: Realized
uuid: 727ea6be-7237-553d-a02b-416caedc37c3
object-type: technique

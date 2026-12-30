Source: resources/atlas/original/ATLAS-2026.12.yaml

name: Exfiltration via AI Inference API
description: 'Adversaries may exfiltrate information from a victim-controlled AI model or service through responses returned by its inference API. Transferred information may include predictions, scores, embeddings, generated content (e.g. text or images), or other sensitive information disclosed in model responses. Responses may be received directly or relayed through an intermediary.


  Adversaries may submit inputs designed to cause information to be returned through ordinary API response fields or streaming outputs. The inference API response serves as the transfer channel, including when adversaries use valid accounts or credentials to obtain responses as part of an unauthorized extraction operation.


  Received responses may be gathered as [Outputs from AI Models](/techniques/AML.T0135), analyzed to obtain [Training Data Information from AI Models](/techniques/AML.T0137), used to [Craft Adversarial Data](/techniques/AML.T0043), or to [Replicate Behavior from Model Outputs](/techniques/AML.T0005.001).'
references: []
created-date: '2021-05-13'
modified-date: '2026-10-28'
platforms:
- Predictive AI
- Generative AI
- Agentic AI
id: AML.T0024
maturity: Realized
uuid: 85fed2c6-e2df-595e-88bf-f356a17cec21
object-type: technique

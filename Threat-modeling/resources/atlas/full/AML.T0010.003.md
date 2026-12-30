Source: resources/atlas/original/ATLAS-2026.12.yaml

name: Model Repository
description: 'Adversaries may abuse model repositories or other model distribution services to introduce compromised models into downstream AI systems. They may replace published artifacts, manipulate model versions or references that consumers resolve, or publish malicious models under identities or locations that consumers trust.


  The repository or distribution service need not itself be compromised. Adversaries may use legitimate publishing functionality or control an upstream account, namespace, or artifact referenced by a downstream workflow. Consumers may retrieve the compromised model for inference, fine-tuning, or incorporation into another application.'
references: []
created-date: '2021-05-13'
modified-date: '2026-10-28'
platforms:
- Predictive AI
- Generative AI
- Agentic AI
id: AML.T0010.003
maturity: Realized
uuid: 1a1c3b28-eeab-52d0-87cf-4ba0a7ff687a
object-type: technique

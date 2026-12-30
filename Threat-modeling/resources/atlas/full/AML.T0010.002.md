Source: resources/atlas/original/ATLAS-2026.12.yaml

name: Data Repository
description: 'Adversaries may abuse data repositories or other dataset distribution services to introduce compromised data into downstream AI workflows. They may replace or modify published datasets, manipulate versions or references that consumers resolve, or publish malicious datasets under identities or locations that consumers trust.


  The repository or distribution service need not itself be compromised. Adversaries may use legitimate publishing functionality or control an upstream account, namespace, or artifact referenced by a downstream workflow. Compromised data may subsequently be downloaded, synchronized, or incorporated into training, fine-tuning, evaluation, or retrieval systems.'
references: []
created-date: '2021-05-13'
modified-date: '2026-10-28'
platforms:
- Predictive AI
- Generative AI
- Agentic AI
id: AML.T0010.002
maturity: Realized
uuid: ca5a090b-feaf-575d-98c6-61930fffc5b5
object-type: technique

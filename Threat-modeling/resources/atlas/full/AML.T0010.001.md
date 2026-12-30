Source: resources/atlas/original/ATLAS-2026.12.yaml

name: Software
description: 'Adversaries may target software packages that are commonly used in AI-enabled systems or are part of the AI DevOps lifecycle. This can include deep learning frameworks used to build AI models (e.g. PyTorch, TensorFlow, Jax), generative AI integration frameworks (e.g. LangChain, LangFlow), inference engines, and AI DevOps tools. They may also target the dependency chains of any of these software packages [[pytorch]]. Additionally, adversaries may target specific components used by AI software such as configuration files [[pillar]] or example usage of AI packages, which may be distributed in Jupyter notebooks [[medium]].


  Adversaries may compromise legitimate packages [[aws]] or publish malicious software to a namesquatted location [[pytorch]]. They may target package names that are hallucinated by large language models [[trendmicro]] (see: Publish Hallucinated Entities). They may also perform an [AI Supply Chain Rug Pull](/techniques/AML.T0109) in which they first publish a legitimate package and then publish a malicious version once they reach a critical mass of users.'
references:
- id: aws
  title: 'Security Update for Amazon Q Developer Extension for Visual Studio Code (Version #1.84)'
  url: https://aws.amazon.com/security/security-bulletins/AWS-2025-015/
- id: medium
  title: 'Careful Who You Colab With: abusing google colaboratory'
  url: https://medium.com/mlearning-ai/careful-who-you-colab-with-fa8001f933e7
- id: pillar
  title: 'New Vulnerability in GitHub Copilot and Cursor: How Hackers Can Weaponize Code Agents'
  url: https://www.pillar.security/blog/new-vulnerability-in-github-copilot-and-cursor-how-hackers-can-weaponize-code-agents
- id: pytorch
  title: Compromised PyTorch-nightly dependency chain between December 25th and December 30th, 2022.
  url: https://pytorch.org/blog/compromised-nightly-dependency/
- id: trendmicro
  title: 'Slopsquatting: When AI Agents Hallucinate Malicious Packages'
  url: https://www.trendmicro.com/vinfo/us/security/news/cybercrime-and-digital-threats/slopsquatting-when-ai-agents-hallucinate-malicious-packages
created-date: '2021-05-13'
modified-date: '2026-10-28'
platforms:
- Predictive AI
- Generative AI
- Agentic AI
attack-reference:
  id: T1195.002
  url: https://attack.mitre.org/techniques/T1195/002/
id: AML.T0010.001
maturity: Realized
uuid: 3bf297c5-2ab2-573a-aa4e-f20af3d2643c
object-type: technique

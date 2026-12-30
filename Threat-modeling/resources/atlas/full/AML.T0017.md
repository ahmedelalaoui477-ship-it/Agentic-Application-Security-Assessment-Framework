Source: resources/atlas/original/ATLAS-2026.12.yaml

name: Develop Capabilities
description: 'Adversaries may develop their own capabilities to support operations. This process encompasses identifying requirements, building or adapting solutions, validating or packaging capabilities, and preparing them for deployment. Capabilities used to support attacks on AI-enabled systems are not necessarily AI-based themselves. Adversaries may also use autonomous AI agents to iteratively develop capabilities, including exploit methods for known or previously unknown software vulnerabilities.


  Examples include creating adversarial AI attacks, developing websites containing malicious instructions for AI agents, crafting malicious AI artifacts, building malware, or implementing software exploits.


  Hardware-focused capabilities may include malicious accelerator logic, workloads that induce memory faults, and tools for collecting and interpreting side-channel measurements. Development may involve characterizing the target hardware, identifying vulnerable memory locations or computations, and testing the capability against representative AI workloads.[[evil-from-within]][[gpuhammer]][[barracuda]]'
references:
- id: evil-from-within
  title: 'Evil from Within: Machine Learning Backdoors through Hardware Trojans'
  url: https://arxiv.org/abs/2304.08411
- id: gpuhammer
  title: 'GPUHammer: Rowhammer Attacks on GPU Memories are Practical'
  url: https://www.gpuhammer.com/
- id: barracuda
  title: 'BarraCUDA: Edge GPUs do Leak DNN Weights'
  url: https://www.usenix.org/conference/usenixsecurity25/presentation/horvath
created-date: '2023-10-25'
modified-date: '2026-11-27'
platforms:
- Predictive AI
- Generative AI
- Agentic AI
- Cyber
- Hardware
attack-reference:
  id: T1587
  url: https://attack.mitre.org/techniques/T1587/
id: AML.T0017
maturity: Realized
uuid: 07ba3218-6e26-5eed-8017-4a2e8c0cbd5d
object-type: technique

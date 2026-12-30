Source: resources/atlas/original/ATLAS-2026.12.yaml

name: Hardware
description: 'Adversaries may target AI systems by disrupting or manipulating the hardware supply chain. AI models often run on specialized hardware accelerators such as GPUs, TPUs, or embedded devices, but may also be optimized to operate on CPUs.


  Adversaries may introduce malicious logic into accelerator designs or third-party hardware components before they are integrated into a downstream AI system. The resulting hardware trojan may selectively substitute model parameters or alter computations during inference, causing misclassifications or other adversary-influenced outputs.[[evil-from-within]]


  The malicious logic in a compromised accelerator design may remain inactive until a specific accelerator unit is programmed with a backdoor that runs the logic. Malicious functionality may additionally execute only when the backdoor processes a selected model or encounters a particular trigger condition, allowing ordinary operation to appear unaffected, for example, via [Activate Hardware Trojan](/techniques/AML.T0152). Verification of the model artifact alone may therefore leave malicious behavior in the underlying hardware unexamined.[[evil-from-within]][[hamlock]]'
references:
- id: evil-from-within
  title: 'Evil from Within: Machine Learning Backdoors through Hardware Trojans'
  url: https://arxiv.org/abs/2304.08411
- id: hamlock
  title: 'HAMLOCK: HArdware-Model LOgically Combined attacK'
  url: https://www.usenix.org/conference/usenixsecurity26/presentation/amgain
created-date: '2021-05-13'
modified-date: '2026-11-27'
platforms:
- Predictive AI
- Generative AI
- Agentic AI
- Hardware
attack-reference:
  id: T1195.003
  url: https://attack.mitre.org/techniques/T1195/003/
id: AML.T0010.000
maturity: Feasible
uuid: e0774a36-8183-5b12-a76c-492b904f32d7
object-type: technique

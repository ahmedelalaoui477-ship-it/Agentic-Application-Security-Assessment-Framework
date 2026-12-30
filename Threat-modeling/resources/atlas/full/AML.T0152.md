Source: resources/atlas/original/ATLAS-2026.12.yaml

name: Activate Hardware Trojan
description: 'Adversaries may deliberately establish conditions that activate malicious functionality embedded in hardware used by an AI system. The activated functionality may substitute model parameters or alter computations and outputs to produce adversary-selected behavior.


  Activation depends on the conditions implemented in the trojan. These may include execution of a selected model or the occurrence of particular internal activation values. An adversary may submit inputs that cause the AI system to reach the trigger condition. Malicious accelerator logic may replace model weights when a selected model runs. Backdoors may also span the model and hardware, with malicious hardware detecting trigger-related activity inside the model and changing its output scores to influence the prediction.[[evil-from-within]][[hamlock]]


  The malicious logic may be introduced through [Supply Chain Compromise: Hardware](/techniques/AML.T0010.000). An adversary may configure the trigger and payload during capability development, then activate the functionality after the compromised component is deployed.


  When activation depends on a pattern embedded in inference data, adversaries may [Insert Backdoor Trigger](/techniques/AML.T0043.004) to prepare that data. The resulting hardware behavior may alter inference while preserving expected behavior for inputs or execution conditions that do not activate the trojan.[[evil-from-within]][[hamlock]]'
references:
- id: evil-from-within
  title: 'Evil from Within: Machine Learning Backdoors through Hardware Trojans'
  url: https://arxiv.org/abs/2304.08411
- id: hamlock
  title: 'HAMLOCK: HArdware-Model LOgically Combined attacK'
  url: https://www.usenix.org/conference/usenixsecurity26/presentation/amgain
created-date: '2026-11-27'
modified-date: '2026-11-27'
platforms:
- Hardware
id: AML.T0152
maturity: Feasible
uuid: c83b2181-d069-5438-9b63-880130cdd088
object-type: technique

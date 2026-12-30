Source: resources/atlas/original/ATLAS-2026.12.yaml

name: Hardware Trojans
description: 'Adversaries may develop or modify hardware logic to introduce malicious functionality into components used by AI systems. Development may involve altering an accelerator design or creating malicious logic for integration into a hardware component.


  Adversaries may implement conditions that selectively activate the functionality, such as recognition of a particular model or detection of specific internal activation values. Payloads may substitute model parameters or manipulate intermediate computations and output values. Backdoor functionality may be distributed across modifications to the model and malicious logic within the accelerator.[[evil-from-within]][[hamlock]]


  Development may include testing the trigger and payload against representative AI workloads and evaluating changes to circuit area, power consumption, execution time, and normal model behavior. The resulting capability may be prepared for introduction via  [Supply Chain Compromise: Hardware](/techniques/AML.T0010.000) followed by  [Activate Hardware Trojan](/techniques/AML.T0152) in a deployed system.[[evil-from-within]][[hamlock]]'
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
id: AML.T0017.004
maturity: Feasible
uuid: 98bd72ce-02c8-5f7f-9796-70a06b8aea8d
object-type: technique

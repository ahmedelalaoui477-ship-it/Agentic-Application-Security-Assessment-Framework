Source: resources/atlas/original/ATLAS-2026.12.yaml

name: Induce Hardware Faults
description: 'Adversaries may intentionally induce errors in hardware used by an AI system to alter its computations, corrupt stored data, disrupt operation, or defeat access controls. Faults may affect model parameters, intermediate values, executable instructions, or memory-management structures.


  Adversaries may induce faults through several mechanisms:

  - **Memory disturbance:** Repeatedly accessing memory locations to induce bit flips in other locations. Rowhammer attacks against GPU memory may corrupt model weights and memory-management structures.[[gpuhammer]][[gpubreach]]

  - **Electrical disturbance:** Causing power fluctuations that disrupt AI hardware. Malicious circuits on a shared FPGA may cause model weights to repeat incorrectly during transfer, reducing inference accuracy.[[deep-dup]]

  - **Physical fault injection:** Applying a physical disturbance to a device during execution. Laser injection may disrupt embedded neural network computations and cause misclassification.[[deep-laser]]


  Access requirements vary by mechanism. Software-induced faults may require the ability to execute workloads on susceptible shared hardware, while direct physical injection requires access to the target device. Adversaries may characterize vulnerable locations or execution stages and influence memory placement or attack timing to affect selected data or operations.[[gpuhammer]][[gpubreach]]


  Corruption of model parameters or computations may [Erode AI Model Integrity](/techniques/AML.T0031). Faults that cause device errors or resets may produce [Denial of AI Service](/techniques/AML.T0029), while corruption of address translation structures may provide unauthorized access to other workloads'' memory.[[gputhor]][[gpubreach]]'
references:
- id: gpuhammer
  title: 'GPUHammer: Rowhammer Attacks on GPU Memories are Practical'
  url: https://www.gpuhammer.com/
- id: gpubreach
  title: 'GPUBreach: Privilege Escalation Attacks on GPUs using Rowhammer'
  url: https://gpubreach.ca/
- id: deep-dup
  title: 'Deep-Dup: An Adversarial Weight Duplication Attack Framework to Crush Deep Neural Network in Multi-Tenant FPGA'
  url: https://arxiv.org/abs/2011.03006
- id: deep-laser
  title: 'DeepLaser: Practical Fault Attack on Deep Neural Networks'
  url: https://arxiv.org/abs/1806.05859
- id: gputhor
  title: 'GPUThor: Amplifying Rowhammer Attacks via Non-Uniform Patterns to Exploit ECC-Protected GPUs'
  url: https://gputhor.com/
created-date: '2026-11-27'
modified-date: '2026-11-27'
platforms:
- Hardware
id: AML.T0151
maturity: Feasible
uuid: 6d69abb5-0ca9-56ee-9e45-743b53e62ccd
object-type: technique

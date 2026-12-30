Source: resources/atlas/original/ATLAS-2026.12.yaml

name: Collect Data from Accelerator Memory
description: 'Adversaries may collect sensitive information from the memory of GPUs or other hardware accelerators used by AI systems. Targeted information may include model parameters, inference inputs and outputs, or intermediate representations produced during model inference.


  Adversaries may exploit incomplete memory initialization or sanitization to recover data left by another workload. A malicious workload executing on a shared accelerator may read residual values and copy them into memory accessible to the adversary. This may expose intermediate inference data from GPU local memory across process and container boundaries.[[leftoverlocals]]


  Adversaries may also obtain access to another workload''s memory by exploiting failures in memory isolation. GPU page table corruption may enable unauthorized access to model weights and other data in accelerator memory.[[gpubreach]]


  Collected values may require interpretation or reconstruction. Adversaries may identify a model from exposed weights or memory patterns, locate intermediate representations, and combine recovered values with known model components to reconstruct outputs. Recovered intermediate values may help adversaries reconstruct an LLM''s responses.[[leftoverlocals]]


  Recovered parameters may support [AI Artifact Collection](/techniques/AML.T0035), while reconstructed responses may be gathered as [Outputs from AI Models](/techniques/AML.T0135).'
references:
- id: leftoverlocals
  title: 'LeftoverLocals: Listening to LLM responses through leaked GPU local memory'
  url: https://blog.trailofbits.com/2024/01/16/leftoverlocals-listening-to-llm-responses-through-leaked-gpu-local-memory/
- id: gpubreach
  title: 'GPUBreach: Privilege Escalation Attacks on GPUs using Rowhammer'
  url: https://gpubreach.ca/
created-date: '2026-11-27'
modified-date: '2026-11-27'
platforms:
- Hardware
id: AML.T0153
maturity: Feasible
uuid: 9ab1af91-6c8f-590e-bebe-eceeef1467a1
object-type: technique

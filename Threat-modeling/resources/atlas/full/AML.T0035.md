Source: resources/atlas/original/ATLAS-2026.12.yaml

name: AI Artifact Collection
description: 'Adversaries may collect AI artifacts for [Exfiltration](/tactics/AML.TA0010) or for use in [AI Attack Adaptation](/tactics/AML.TA0001). AI artifacts include models and datasets as well as telemetry data produced when interacting with a model.


  Adversaries may recover serialized models from filesystems, object stores, application packages, or embedded resources in native libraries. They may parse serialization structures to recover complete model artifacts from larger files. When models are encrypted at rest, adversaries may instrument the application or inference runtime to capture decrypted model artifacts as they become available in memory during execution.[[breaking-safetycore]][[google-photos-extraction]]'
references:
- id: breaking-safetycore
  title: 'Breaking SafetyCore: Exploring the Risks of On-Device AI Deployment'
  url: https://arxiv.org/abs/2509.06371
- id: google-photos-extraction
  title: 'Google Photos'' AI Models: The Secret Sauce That Can Be Stolen'
  url: https://skyld.io/google-photos-model-extraction
created-date: '2021-05-13'
modified-date: '2026-11-27'
platforms:
- Predictive AI
- Generative AI
- Agentic AI
id: AML.T0035
maturity: Realized
uuid: 801658f2-81cd-5935-93c7-5e6e2d80e669
object-type: technique

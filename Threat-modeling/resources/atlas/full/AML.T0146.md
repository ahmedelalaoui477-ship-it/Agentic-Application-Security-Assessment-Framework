Source: resources/atlas/original/ATLAS-2026.12.yaml

name: Transform AI Model for Attack Development
description: "Adversaries may transform an acquired AI model into a representation that supports attack development or manipulation not readily supported by the model's original deployment format. Deployed model artifacts may expose the model architecture and parameters, while lacking support for gradient computation or modification.\n\nTransformations may include decompiling model artifacts into editable computation graphs, converting models between frameworks, converting quantized weights to floating-point approximations, and translating unsupported operations.[[reom-arxiv]] The transformed model may enable offline experimentation without additional interaction with the deployed model. Adversaries may assess whether it sufficiently preserves the original model's performance and behavior. \n\nAdversaries use the architecture and parameters contained in acquired model artifacts to reconstruct a representation suitable for further analysis or modification. The transformed representation may\
  \ support [White-Box Optimization](/techniques/AML.T0043.000) or subsequent modification of the model. Conversion and dequantization can enable gradient computation for adversarial input generation. Decompilation into an editable computation graph can enable insertion of backdoor logic or other changes to model behavior.[[breaking-safetycore]][[deeppayload]]"
references:
- id: reom-arxiv
  title: Investigating White-Box Attacks for On-Device Models
  url: https://arxiv.org/abs/2402.05493
- id: breaking-safetycore
  title: 'Breaking SafetyCore: Exploring the Risks of On-Device AI Deployment'
  url: https://arxiv.org/abs/2509.06371
- id: deeppayload
  title: 'DeepPayload: Black-box Backdoor Attack on Deep Learning Models through Neural Payload Injection'
  url: https://arxiv.org/abs/2101.06896
created-date: '2026-11-27'
modified-date: '2026-11-27'
platforms:
- Predictive AI
id: AML.T0146
maturity: Demonstrated
uuid: 1f274673-d891-5d0f-bcf1-2ada4fc95758
object-type: technique

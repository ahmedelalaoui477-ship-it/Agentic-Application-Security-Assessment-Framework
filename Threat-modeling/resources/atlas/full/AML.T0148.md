Source: resources/atlas/original/ATLAS-2026.12.yaml

name: Embed Malicious Code in AI Artifacts
description: 'Adversaries may embed executable payloads in AI artifacts or their bundled components to cause malicious code to run when the artifacts are deserialized, loaded, used for training or inference, or otherwise processed. Payloads may be carried in serialized objects, executable model components, metadata, configuration files, or associated scripts. Execution depends on how the consuming software loads, interprets, or invokes the affected components.


  Adversaries may abuse serialization features of common model file formats that invoke code during object reconstruction, allowing payloads to execute during deserialization.[[python-pickle]] They may also place executable code in model layers, such as Keras Lambda layers, that run during loading, training, or inference while preserving expected model outputs.[[model-confusion]][[models-are-code]] Model computation graphs may contain operations that perform unauthorized file reads or writes through functionality supported by the AI framework.[[models-are-code]]


  Adversaries may place payloads in artifact metadata, configuration files, or templates that a loader or runtime interprets to invoke functions or evaluate code. Execution may result from unsafe configuration processing or vulnerabilities in template interpretation.[[model-metadata-rce]][[gguf-template-rce]] They may also embed malicious functionality in custom model implementations or scripts distributed with an artifact, which execute when the consuming workflow imports or invokes that code.[[custom-model-code]][[malhug]]


  Payloads may be concealed within model parameters or other artifact data and reconstructed by an embedded loader. Researchers demonstrated hiding a malware payload in tensor values and using code invoked during deserialization to recover and execute it.[[weaponizing-models]]


  An artifact may retain its expected AI functionality while the payload performs malicious actions. Activation may rely on [User Execution: Unsafe AI Artifacts](/techniques/AML.T0011.000), but may also be triggered by an adversary via [Exploit Automated Artifact Processing Pipeline](/techniques/AML.T0119) or [Event Triggered Execution](/techniques/AML.T0142).'
references:
- id: python-pickle
  title: 'Python documentation: pickle'
  url: https://docs.python.org/3/library/pickle.html
- id: model-confusion
  title: Model Confusion - Weaponizing ML models for red teams and bounty hunters
  url: https://5stars217.github.io/2023-08-08-red-teaming-with-ml-models
- id: models-are-code
  title: Machine Learning Models are Code
  url: https://hiddenlayer.com/research/models-are-code
- id: model-metadata-rce
  title: Remote Code Execution With Modern AI/ML Formats and Libraries
  url: https://unit42.paloaltonetworks.com/rce-vulnerabilities-in-ai-python-libraries
- id: gguf-template-rce
  title: Remote Code Execution by Server-Side Template Injection in Model Metadata
  url: https://github.com/abetlen/llama-cpp-python/security/advisories/GHSA-56xg-wfcc-g829
- id: custom-model-code
  title: Customizing models
  url: https://huggingface.co/docs/transformers/custom_models
- id: malhug
  title: 'Models Are Codes: Towards Measuring Malicious Code Poisoning Attacks on Pre-trained Model Hubs'
  url: https://arxiv.org/html/2409.09368v1
- id: weaponizing-models
  title: Weaponizing ML Models with Ransomware
  url: https://www.hiddenlayer.com/research/weaponizing-machine-learning-models-with-ransomware
created-date: '2026-11-27'
modified-date: '2026-11-27'
platforms:
- Predictive AI
- Generative AI
- Agentic AI
id: AML.T0148
maturity: Realized
uuid: 03e220af-62ec-517f-afda-c348c681c321
object-type: technique

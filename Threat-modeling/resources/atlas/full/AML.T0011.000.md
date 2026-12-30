Source: resources/atlas/original/ATLAS-2026.12.yaml

name: Unsafe AI Artifacts
description: 'Adversaries may develop new AI artifacts or manipulate existing AI artifacts that have a deleterious effect when loaded, executed, interpreted, or used for inference by a victim. The unsafe artifacts may continue to work as expected from the victim''s perspective.


  Unsafe AI artifacts may include serialized models, model packages, and bundled components such as prompt or chat templates, tokenizer metadata, configuration, pre-processing logic, post-processing logic, or other executable or behavior-shaping metadata.


  An unsafe artifact may exploit deserialization or another software vulnerability to execute code on the host. However, exploitation of a software vulnerability is not required. An artifact may instead use functionality intentionally supported by an AI runtime to alter model context, model outputs, safety behavior, or agent actions.


  Adversaries may introduce unsafe artifacts through a [Supply Chain Compromise](/techniques/AML.T0010). Execution may occur when a user loads the artifact, starts an inference runtime, submits an inference request, or otherwise causes the artifact''s bundled logic to be processed.'
references: []
created-date: '2021-05-13'
modified-date: '2026-07-31'
platforms:
- Predictive AI
- Generative AI
- Agentic AI
- Cyber
id: AML.T0011.000
maturity: Realized
uuid: a5cc5062-f672-510a-8a4f-a8d1aa7f5024
object-type: technique

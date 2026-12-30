Source: resources/atlas/original/ATLAS-2026.12.yaml

name: Stage Capabilities
description: 'Adversaries may upload, install, or otherwise set up capabilities that can be used during targeting. To support their operations, an adversary may need to take capabilities they developed ([Develop Capabilities](/techniques/AML.T0017)) or obtained ([Obtain Capabilities](/techniques/AML.T0016)) and stage them on infrastructure under their control. These capabilities may be staged on infrastructure that was previously purchased/rented by the adversary ([Acquire Infrastructure](/techniques/AML.T0008)) or was otherwise compromised by them. Capabilities may also be staged on web services, such as GitHub, model registries, such as Hugging Face, or container registries.


  Adversaries may stage a variety of AI Artifacts including poisoned datasets ([Publish Poisoned AI Artifacts: Datasets](/techniques/AML.T0115.000)), malicious models ([Publish Poisoned AI Artifacts: Models](/techniques/AML.T0115.001)), and prompt injections. They may target names of legitimate companies or products, engage in typosquatting, or use hallucinated entities ([Discover LLM Hallucinations](/techniques/AML.T0062)).'
references: []
created-date: '2025-04-16'
modified-date: '2026-05-27'
platforms:
- Cyber
id: AML.T0079
maturity: Realized
uuid: fc992978-dd6d-58dc-861f-c3429a75e3ee
object-type: technique

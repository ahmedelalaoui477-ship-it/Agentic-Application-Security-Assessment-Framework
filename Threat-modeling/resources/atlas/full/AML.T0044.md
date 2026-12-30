Source: resources/atlas/original/ATLAS-2026.12.yaml

name: Full AI Model Access
description: 'Adversaries may gain full "white-box" access to an AI model. This means the adversary has complete knowledge of the model architecture, its parameters, and class ontology. They may exfiltrate the model to [Craft Adversarial Data](/techniques/AML.T0043) and [Verify Attack](/techniques/AML.T0042) in an offline environment where it is hard to detect their behavior.


  Adversaries may obtain this access by locating deployed models through [Discover AI Artifacts](/techniques/AML.T0007) and recovering them through [AI Artifact Collection](/techniques/AML.T0035).'
references: []
created-date: '2021-05-13'
modified-date: '2026-11-27'
platforms:
- Predictive AI
- Generative AI
- Agentic AI
id: AML.T0044
maturity: Demonstrated
uuid: 5e652b34-b92f-5b43-afca-36f9cbf9d7c1
object-type: technique

Source: resources/atlas/original/ATLAS-2026.12.yaml

name: Container Registry
description: 'An adversary may compromise a victim''s container registry by pushing a manipulated container image and overwriting an existing container name and/or tag. Users of the container registry as well as automated CI/CD pipelines may pull the adversary''s container image, compromising their AI Supply Chain. This can affect development and deployment environments.


  Container images may include AI models, so the compromised image could have an AI model which was manipulated by the adversary (See [Manipulate AI Model Artifact](/techniques/AML.T0018)).'
references: []
created-date: '2024-04-11'
modified-date: '2026-05-27'
platforms:
- Predictive AI
- Generative AI
- Agentic AI
id: AML.T0010.004
maturity: Demonstrated
uuid: 757f3580-72e6-514d-9770-af3ee98a1a0b
object-type: technique

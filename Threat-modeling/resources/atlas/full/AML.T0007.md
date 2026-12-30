Source: resources/atlas/original/ATLAS-2026.12.yaml

name: Discover AI Artifacts
description: 'Adversaries may search private sources to identify AI learning artifacts that exist on the system and gather information about them. These artifacts can include models, datasets, and model configurations. Adversaries may search the software stack used to train and deploy models, training and testing data management systems, container registries, software repositories, and model zoos.


  Adversaries may inspect filesystems, object stores, application packages, and embedded resources in native libraries to locate deployed models. Recognizable file extensions, file signatures, serialization identifiers, framework dependencies, and references in application code or logs may reveal model locations, formats, and loading or decryption routines.[[breaking-safetycore]][[google-photos-extraction]]


  This information can be used to identify targets for [AI Artifact Collection](/techniques/AML.T0035), exfiltration, or disruption, and to tailor and improve attacks.'
references:
- id: google-photos-extraction
  title: 'Google Photos'' AI Models: The Secret Sauce That Can Be Stolen'
  url: https://skyld.io/google-photos-model-extraction
- id: breaking-safetycore
  title: 'Breaking SafetyCore: Exploring the Risks of On-Device AI Deployment'
  url: https://arxiv.org/abs/2509.06371v1
created-date: '2021-05-13'
modified-date: '2026-11-27'
platforms:
- Predictive AI
- Generative AI
- Agentic AI
id: AML.T0007
maturity: Demonstrated
uuid: 0855cdf6-5b4f-5586-a658-942b7222ede7
object-type: technique

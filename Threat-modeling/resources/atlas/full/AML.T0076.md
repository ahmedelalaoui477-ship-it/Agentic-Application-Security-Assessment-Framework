Source: resources/atlas/original/ATLAS-2026.12.yaml

name: Corrupt AI Model Files to Impair Scanning
description: 'Adversaries may deliberately corrupt the serialized contents or archive structure of an AI model file to prevent model scanners from detecting embedded malicious code. The corruption exploits differences between how scanners inspect model files and how model-loading software processes them.


  Adversaries may introduce malformed data into a serialized model file so that a scanner stops analysis without flagging dangerous operations. During loading, the deserializer may execute embedded malicious code before encountering the malformed data and failing.[[malicious-ml-models]]


  Adversaries may also manipulate model archive metadata, such as filenames or checksums, to trigger scanner errors while preserving the model loader''s ability to process the archive and execute its embedded payload. In these cases, model loading may complete successfully despite the corruption.[[picklescan-four-vulnerabilities]][[picklescan-three-vulnerabilities]]'
references:
- id: malicious-ml-models
  title: Malicious ML models discovered on Hugging Face platform
  url: https://www.reversinglabs.com/blog/rl-identifies-malware-ml-model-hosted-on-hugging-face
- id: picklescan-four-vulnerabilities
  title: 'Bypassing picklescan: Sonatype Discovers Four Vulnerabilities'
  url: https://www.sonatype.com/blog/bypassing-picklescan-sonatype-discovers-four-vulnerabilities
- id: picklescan-three-vulnerabilities
  title: 'PyTorch Users at Risk: Unveiling 3 Zero-Day PickleScan Vulnerabilities'
  url: https://jfrog.com/blog/unveiling-3-zero-day-vulnerabilities-in-picklescan
created-date: '2025-04-14'
modified-date: '2026-11-27'
platforms:
- Predictive AI
- Generative AI
- Agentic AI
id: AML.T0076
maturity: Realized
uuid: 50640a13-8791-5642-bbe7-c199c93d1b45
object-type: technique

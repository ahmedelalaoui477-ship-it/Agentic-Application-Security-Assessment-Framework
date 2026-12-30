Source: resources/atlas/original/ATLAS-2026.12.yaml

name: Exploitation for Stealth
description: 'Adversaries may exploit software vulnerabilities to conceal malicious content or activity from security scanning, monitoring, or review. Flaws in how software identifies, parses, or evaluates inputs may allow adversary-controlled content to escape inspection or receive an incorrect security classification.


  Security tools may interpret content differently from the systems that ultimately process it. Adversaries may exploit these differences or flaws in detection logic so that malicious content goes unexamined or its risk is understated, while remaining functional in the target system.[[picklescan-four-vulnerabilities]][[picklescan-three-vulnerabilities]]'
references:
- id: picklescan-four-vulnerabilities
  title: 'Bypassing picklescan: Sonatype Discovers Four Vulnerabilities'
  url: https://www.sonatype.com/blog/bypassing-picklescan-sonatype-discovers-four-vulnerabilities
- id: picklescan-three-vulnerabilities
  title: 'PyTorch Users at Risk: Unveiling 3 Zero-Day PickleScan Vulnerabilities'
  url: https://jfrog.com/blog/unveiling-3-zero-day-vulnerabilities-in-picklescan
created-date: '2026-01-30'
modified-date: '2026-12-23'
platforms:
- Cyber
attack-reference:
  id: T1211
  url: https://attack.mitre.org/techniques/T1211/
id: AML.T0107
maturity: Demonstrated
uuid: 1f612544-c939-5d60-ad34-2d0644622e1f
object-type: technique

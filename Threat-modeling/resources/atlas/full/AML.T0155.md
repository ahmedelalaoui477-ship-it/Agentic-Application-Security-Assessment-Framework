Source: resources/atlas/original/ATLAS-2026.12.yaml

name: Exploitation for Defense Impairment
description: 'Adversaries may exploit software vulnerabilities to weaken, disable, or disrupt defenses protecting AI systems. Vulnerabilities may affect defensive mechanisms or the software that controls them.


  Flaws in trust checks or protection of security settings may let adversaries change or disable safeguards without the required permissions. This may weaken restrictions on subsequent activity or remove requirements for human approval.[[keras-safe-mode]][[deepseek-harness]]'
references:
- id: keras-safe-mode
  title: Bypassing Keras safe_mode (again) for Arbitrary Code Execution
  url: https://github.com/io-no/CVE-Reports/issues/5
- id: deepseek-harness
  title: 'CVE-2026-82533: DeepSeek Harness Vulnerability Lets AI Agents Escape Their Own Sandbox'
  url: https://www.ox.security/blog/cve-2026-82533-deepseek-harness-ai-agent-sandbox-escape
created-date: '2026-12-23'
modified-date: '2026-12-23'
platforms:
- Cyber
id: AML.T0155
maturity: Demonstrated
uuid: 1b4a82c4-34a6-5182-9225-c809d8acd8b5
object-type: technique

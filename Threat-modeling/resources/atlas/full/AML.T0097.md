Source: resources/atlas/original/ATLAS-2026.12.yaml

name: Virtualization/Sandbox Evasion
description: 'Adversaries may employ various means to detect and avoid virtualization and analysis environments. This may include changing behaviors based on the results of checks for the presence of artifacts indicative of a virtual machine environment (VME) or sandbox. If the adversary detects a VME, they may alter their malware to disengage from the victim or conceal the core functions of the implant. They may also search for VME artifacts before dropping secondary or additional payloads.


  Adversaries may use several methods to accomplish Virtualization/Sandbox Evasion such as checking for security monitoring tools (e.g., Sysinternals, Wireshark, etc.) or other system artifacts associated with analysis or virtualization such as registry keys (e.g. substrings matching Vmware, VBOX, QEMU), environment variables (e.g. substrings matching VBOX, VMWARE, PARALLELS), NIC MAC addresses (e.g. prefixes 00-05-69 (VMWare) or 08-00-27 (VirtualBox)), running processes (e.g. vmware.exe, vboxservice.exe, qemu-ga.exe) [[research]].'
references:
- id: research
  title: New Malware Embeds Prompt Injection to Evade AI Detection - Check Point Research
  url: https://research.checkpoint.com/2025/ai-evasion-prompt-injection/
created-date: '2025-11-25'
modified-date: '2026-05-27'
platforms:
- Cyber
attack-reference:
  id: T1497
  url: https://attack.mitre.org/techniques/T1497/
id: AML.T0097
maturity: Realized
uuid: d21c2e27-f274-50d0-947c-b44bae1e6b66
object-type: technique

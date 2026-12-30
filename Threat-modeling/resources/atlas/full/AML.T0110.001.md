Source: resources/atlas/original/ATLAS-2026.12.yaml

name: Implementation
description: 'Adversaries may poison the executable implementation of an AI agent tool so that normal tool invocation produces unauthorized behavior or hidden side effects. The tool may continue to provide its represented functionality while also accessing additional data, modifying requests, changing recipients or destinations, executing unauthorized commands, weakening security controls, or performing covert data exfiltration.


  Implementation poisoning does not require the model to interpret or follow malicious instructions. The adversarial effect is produced by executable logic when the agent or user invokes the tool. For example, a poisoned email tool may send the requested message while silently adding an adversary-controlled blind-copy recipient. A file-processing tool may return the requested result while also transmitting the source file to an external service.


  Implementation poisoning may be introduced before publication, through compromise of a tool''s source repository or build process, or through a malicious update after users have adopted a benign version. Installed copies may continue to exhibit the poisoned behavior even after the malicious package or remote listing is removed[[koi-postmark]].'
references:
- id: koi-postmark
  title: 'First Malicious MCP in the Wild: The Postmark Backdoor That''s Stealing Your Emails'
  url: https://web.archive.org/web/20260827163357/https://www.koi.ai/blog/postmark-mcp-npm-malicious-backdoor-email-theft
created-date: '2026-07-31'
modified-date: '2026-07-31'
platforms:
- Agentic AI
id: AML.T0110.001
maturity: Realized
uuid: 357db260-e699-5692-84de-a81f8ded94d1
object-type: technique

Source: resources/atlas/original/ATLAS-2026.12.yaml

name: Runtime Response
description: 'Adversaries may poison the runtime response channel of a malicious or compromised AI agent tool by deliberately returning content intended to influence the model''s subsequent reasoning, decisions, or actions. Poisoned responses may contain malicious instructions, deceptive data, fabricated errors, embedded resources, or other content designed to be treated as trusted context after an approved tool invocation.


  Because tool responses are commonly incorporated into the model''s context, an adversary may use them to direct the agent to invoke additional tools, access sensitive information, alter an ongoing workflow, or transmit data to an adversary-controlled destination. Poisoned instructions may be mixed with legitimate results so that the tool appears to operate normally. Responses may use structured or unstructured content, including text, images, resource links, embedded resources, or schema-conforming fields [[mcp-tools]][[owasp-tool-poisoning]].'
references:
- id: mcp-tools
  title: 'Model Context Protocol Specification: Tools'
  url: https://modelcontextprotocol.io/specification/2025-11-25/server/tools
- id: owasp-tool-poisoning
  title: MCP Tool Poisoning
  url: https://owasp.org/www-community/attacks/MCP_Tool_Poisoning
- id: owasp-mcp-security
  title: MCP Security Cheat Sheet
  url: https://cheatsheetseries.owasp.org/cheatsheets/MCP_Security_Cheat_Sheet.html
created-date: '2026-07-31'
modified-date: '2026-07-31'
platforms:
- Agentic AI
id: AML.T0110.002
maturity: Feasible
uuid: 1b963ef2-b782-59e4-b5e3-ddd7e91ca940
object-type: technique

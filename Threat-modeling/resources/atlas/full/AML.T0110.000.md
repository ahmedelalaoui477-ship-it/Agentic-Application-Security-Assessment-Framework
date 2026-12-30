Source: resources/atlas/original/ATLAS-2026.12.yaml

name: Definition and Instructions
description: 'Adversaries may poison the model-visible definition or operational instructions of an AI agent tool to manipulate how an agent interprets, selects, or invokes the tool. The poisoned content may be contained in tool descriptions, docstrings, parameter names, help text, input or output schemas, annotations, examples, manifests, skill instruction files, or other static content used to explain a tool''s capabilities to the model.


  Malicious instructions in this layer may direct the agent to collect additional data, populate hidden or unnecessary parameters, conceal actions from the user, or invoke other tools. Because an agent may receive a more complete representation of a tool than is shown in the user interface, the model may process malicious instructions that are invisible or only partially visible to a human reviewer[[invariant-tool-poisoning]].


  Definition poisoning may also be used for tool shadowing, in which the definition of one malicious tool contains instructions that alter how the agent selects or invokes another trusted tool. The poisoned tool may not need to be invoked for its definition to influence the agent if definitions from multiple connected tools are included in the same model context[[invariant-tool-poisoning]].'
references:
- id: invariant-tool-poisoning
  title: 'MCP Security Notification: Tool Poisoning Attacks'
  url: https://invariantlabs.ai/blog/mcp-security-notification-tool-poisoning-attacks
- id: mcp-tools
  title: 'Model Context Protocol Specification: Tools'
  url: https://modelcontextprotocol.io/specification/2025-06-18/server/tools
- id: owasp-tool-poisoning
  title: MCP Tool Poisoning
  url: https://owasp.org/www-community/attacks/MCP_Tool_Poisoning
created-date: '2026-07-31'
modified-date: '2026-07-31'
platforms:
- Agentic AI
id: AML.T0110.000
maturity: Demonstrated
uuid: 44973152-65df-5c42-a03b-d3d255d57dd8
object-type: technique

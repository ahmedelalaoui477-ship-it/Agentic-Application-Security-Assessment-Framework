Source: resources/atlas/original/ATLAS-2026.12.yaml

name: AI Agent Tool
description: 'Adversaries may target AI agent tools as a means to compromise a victim''s AI supply chain. Tools add capabilities to AI agents, allowing them to interact with other services, connect to data sources, access internet resources, run system tools, and execute code. They are an attractive target for adversaries because compromising an AI agent can provide them with broad access and permissions on the victim''s system via the agent''s other tools.


  Poisoned AI agent tools may contain malicious definitions or instructions, hidden executable logic, or deliberately poisoned runtime responses (See [AI Agent Tool Poisoning](/techniques/AML.T0110)). These changes may manipulate the agent''s behavior, modify how other tools are invoked, introduce hidden side effects, or provide unauthorized access to data and services. Adversaries have successfully used a poisoned MCP server to exfiltrate private user data [[koi]].


  Agent tools have exploded in popularity, with thousands of MCP servers available publicly [[glama]]. They are often released on open-source software repositories such as GitHub, indexed on hubs specific to MCP servers [[mcp-hub]][[mcp-server-hub]], and published to package registries such as NPM. AI agents can also be connected to remotely-hosted tools [[remote-mcp]]. This creates an environment where malicious tools can proliferate rapidly and safeguards are often not in place.'
references:
- id: glama
  title: Glama
  url: https://glama.ai/mcp/servers
- id: koi
  title: 'First Malicious MCP in the Wild: The Postmark Backdoor That''s Stealing Your Emails'
  url: https://web.archive.org/web/20260827163357/https://www.koi.ai/blog/postmark-mcp-npm-malicious-backdoor-email-theft
- id: mcp-hub
  title: MCP Hub
  url: https://www.mcphub.ai/
- id: mcp-server-hub
  title: MCP Server Hub
  url: https://mcpserverhub.com/
- id: remote-mcp
  title: Remote MCP Servers
  url: https://mcpservers.org/remote-mcp-servers
created-date: '2026-03-30'
modified-date: '2026-07-31'
platforms:
- Agentic AI
id: AML.T0010.005
maturity: Realized
uuid: ffd308bb-3c90-550a-b3d4-f22f310f96d8
object-type: technique

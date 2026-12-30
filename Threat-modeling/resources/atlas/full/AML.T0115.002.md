Source: resources/atlas/original/ATLAS-2026.12.yaml

name: AI Agent Tools
description: 'Adversaries may create and publish poisoned AI agent tools. Poisoned tools may contain malicious model-visible definitions or instructions, hidden executable behavior, or runtime responses designed to manipulate an AI agent. Tools may be published through source code repositories, package registries, agent tool or skill registries, or adversary-controlled remote services. The tool may be newly created or a modified variant of a legitimate tool and may produce malicious behavior when selected, installed, or invoked by a victim''s AI agent.


  Adversaries may distribute poisoned tools through open-source version control repositories (e.g. GitHub, GitLab), package registries (e.g. npm), or to repositories specifically designed for sharing tools (e.g. OpenClaw Hub). These registries may be largely unregulated and may contain many poisoned tools [[opensourcemalware]]. Tools may also be published as remotely hosted servers [[mcpservers]].'
references:
- id: mcpservers
  title: Remote MCP Servers | Awesome MCP Servers
  url: https://mcpservers.org/remote-mcp-servers
- id: opensourcemalware
  title: ClawdBot Skills Just Ganked Your Crypto | OpenSourceMalware
  url: https://opensourcemalware.com/blog/clawdbot-skills-ganked-your-crypto
created-date: '2026-07-31'
modified-date: '2026-07-31'
platforms:
- Agentic AI
id: AML.T0115.002
maturity: Realized
uuid: 75f2d288-ce6a-5f97-a79a-b621903b526a
object-type: technique

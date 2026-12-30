Source: resources/atlas/original/ATLAS-2026.12.yaml

name: AI Agent Configuration
description: 'Adversaries may acquire publicly accessible AI agent configuration files to understand agent capabilities, gain unauthorized access to tools and data sources, or identify credentials for further attacks. Configuration files define what tools an agent can use, credentials for external services, system prompts, and behavioral settings, making them valuable resources for adversaries targeting AI agent deployments.


  Once configuration files are acquired, adversaries may perform [Discover AI Agent Configuration](/techniques/AML.T0084) to gain additional insights they can use in their operation or [Credentials from AI Agent Configuration](/techniques/AML.T0083) to harvest secrets.


  AI agent configuration files come in multiple forms depending on the platform and agent framework. Agent configuration files adversaries may target include:

  - System prompts: Files containing agent instructions, behavioral guidelines, and internal logic.

  - Tool configuration: Files defining tools the agent can utilize, including Model Context Protocol (MCP) configs (e.g., `mcp.json`, `claude_desktop_config.json`), IDE-specific configs (e.g., `.claude/settings.json`, `.vscode/tasks.json`), and framework-specific settings that define external tool and data source integrations.

  - Skills and workflows: Files defining agent capabilities, behaviors, or workflows. Often a combination of instructions, scripts, and resources.

  - Environment and deployment configs: Files that control agent deployment and runtime behavior, often environment variables or framework-specific configs.'
references: []
created-date: '2026-04-22'
modified-date: '2026-07-31'
platforms:
- Agentic AI
id: AML.T0002.002
maturity: Demonstrated
uuid: 8eb979a1-1e5a-5955-8a7d-df82ecb14088
object-type: technique

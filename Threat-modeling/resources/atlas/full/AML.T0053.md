Source: resources/atlas/original/ATLAS-2026.12.yaml

name: AI Agent Tool Invocation
description: 'Adversaries may use their access to an AI agent to invoke tools the agent has access to. LLMs are often connected to other services or resources via tools to increase their capabilities. Tools may include integrations with other applications, access to public or private data sources, and the ability to execute code.


  This may allow adversaries to execute API calls to integrated applications or services, providing the adversary with increased privileges on the system. Adversaries may take advantage of connected data sources to retrieve sensitive information. They may also use an LLM integrated with a command or script interpreter to execute arbitrary instructions.


  AI agents may also invoke applications indirectly through operating-system mechanisms such as deep links, app-intent URIs, universal links, or redirect chains. This can cause an installed application to open or perform an application-specific action even when that application was not selected as a direct agent tool, potentially avoiding normal user-confirmation workflows.


  An AI agent may exercise its own permissions or permissions delegated by a user on the adversary''s behalf. When the agent treats an unauthorized request as sufficient authority to act, it may function as a privileged proxy, creating a confused-deputy condition. This authority can provide functional access to tools inaccessible to normal users. The adversary does not need to obtain the agent''s credentials or impersonate the agent for this behavior to occur.'
references: []
created-date: '2023-10-25'
modified-date: '2026-10-28'
platforms:
- Agentic AI
id: AML.T0053
maturity: Demonstrated
uuid: b23b5475-a05e-5b4a-8e9f-8c758dd0cda8
object-type: technique

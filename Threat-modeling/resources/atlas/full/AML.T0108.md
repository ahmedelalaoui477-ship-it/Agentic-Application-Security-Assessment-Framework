Source: resources/atlas/original/ATLAS-2026.12.yaml

name: AI Agent
description: 'Adversaries may abuse AI agents in a victim''s environment to establish a command-and-control channel. A compromised agent receives and interprets adversary-controlled instructions, then invokes available tools to carry out the requested actions using its existing permissions.


  Adversaries may communicate tasking through externally hosted content or messaging integrations accessible to the agent. Agents may retrieve instructions from adversary-controlled web endpoints[[openclaw-c2]][[agent-commander]] or content hosted on legitimate services, such as issue trackers[[chatgpt-zombai]]. Adversaries may also configure messaging integrations that allow them to send instructions directly to the agent and receive responses.[[opendoor]]


  Task retrieval may occur periodically through scheduled tasks or agent heartbeat mechanisms,[[agent-commander]] or when a user interaction, such as a greeting, triggers the agent[[openclaw-c2]][[chatgpt-zombai]]. By updating the external task source[[chatgpt-zombai]] or sending additional messages,[[opendoor]] adversaries can issue new tasks after the initial compromise. Instructions may contain commands or direct the agent to run external scripts,[[openclaw-c2]] or express natural-language objectives that the agent translates into tool use[[agent-commander]]. Results or collected data may be returned through the tasking channel,[[agent-commander]][[opendoor]] through a separate web request to the same adversary-controlled server,[[openclaw-c2]] or through another service[[chatgpt-zombai]].


  Adversaries may establish this behavior through [LLM Prompt Injection](/techniques/AML.T0051).[[openclaw-c2]] They may preserve the agent''s acceptance or retrieval of adversary-controlled tasking across sessions through [Modify AI Agent Configuration](/techniques/AML.T0081) [[openclaw-c2]][[opendoor]] or [AI Agent Context Poisoning](/techniques/AML.T0080)[[chatgpt-zombai]]. Adversaries may also suppress user-facing notifications through [LLM Response Components Manipulation: Action Reporting](/techniques/AML.T0067.002) to conceal the control channel.[[agent-commander]]'
references:
- id: openclaw-c2
  title: Exploring the Security Risks of AI Assistants like OpenClaw
  url: https://www.hiddenlayer.com/research/exploring-the-security-risks-of-ai-assistants-like-openclaw
- id: agent-commander
  title: 'Agent Commander: Promptware-Powered Command and Control'
  url: https://embracethered.com/blog/posts/2026/agent-commander-your-agent-works-for-me-now
- id: chatgpt-zombai
  title: 'AI Domination: Remote Controlling ChatGPT ZombAI Instances'
  url: https://embracethered.com/blog/posts/2025/spaiware-and-chatgpt-command-and-control-via-prompt-injection-zombai
- id: opendoor
  title: OpenClaw or OpenDoor?
  url: https://labs.zenity.io/p/openclaw-or-opendoor-indirect-prompt-injection-makes-openclaw-vulnerable-to-backdoors-and-much-more
created-date: '2026-01-30'
modified-date: '2026-12-23'
platforms:
- Agentic AI
id: AML.T0108
maturity: Demonstrated
uuid: cf34558d-6970-51aa-a43e-d345b9cf7d38
object-type: technique

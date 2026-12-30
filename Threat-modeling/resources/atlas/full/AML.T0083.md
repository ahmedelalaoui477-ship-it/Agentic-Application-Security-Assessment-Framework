Source: resources/atlas/original/ATLAS-2026.12.yaml

name: Credentials from AI Agent Configuration
description: 'Adversaries may access the credentials of other tools or services on a system from the configuration of an AI agent.


  AI Agents often utilize external tools or services to take actions, such as querying databases, invoking APIs, or interacting with cloud resources. To enable these functions, credentials like API keys, tokens, and connection strings are frequently stored in configuration files. While there are secure methods such as dedicated secret managers or encrypted vaults that can be deployed to store and manage these credentials, in practice they are often placed in less protected locations for convenience or ease of deployment. If an attacker can read or extract these configurations, they may obtain valid credentials that allow direct access to sensitive systems outside the agent itself.'
references: []
created-date: '2025-09-30'
modified-date: '2026-05-27'
platforms:
- Agentic AI
id: AML.T0083
maturity: Demonstrated
uuid: 7d34fce6-1c7e-542d-9218-05a4bb7b0826
object-type: technique

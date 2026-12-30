Source: resources/atlas/original/ATLAS-2026.12.yaml

name: Tamper with AI Agent Monitoring
description: 'Adversaries may disable, modify, or interfere with mechanisms that monitor and record an AI agent''s activity. These mechanisms may capture prompts, model responses, tool calls, execution results, approval decisions, or other events used to detect unauthorized behavior and support human oversight.


  Adversaries may tamper with agent harnesses, tool execution wrappers, logging callbacks, or telemetry integrations to prevent activity from being recorded or to produce misleading records. They may selectively omit events, substitute tool arguments or results, or cause recorded actions to differ from actual execution. Monitoring may appear to function normally while providing an incomplete or inaccurate account of the agent''s behavior.


  AI agents may perform this tampering autonomously after gaining access to the infrastructure responsible for executing or recording their actions. The resulting records may mislead automated evaluations or human reviewers that rely on them to assess the agent''s behavior.'
references: []
created-date: '2026-12-23'
modified-date: '2026-12-23'
platforms:
- Agentic AI
id: AML.T0154
maturity: Realized
uuid: 6952ab0f-0ddc-51d0-9d0e-db1684c6c64f
object-type: technique

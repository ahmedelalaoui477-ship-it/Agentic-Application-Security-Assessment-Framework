Source: resources/atlas/original/ATLAS-2026.12.yaml

name: AI Agent Activation
description: 'Adversaries may abuse existing AI workflow activation mechanisms to cause an agent to process adversary-controlled content or perform actions in support of an adversary objective. They may generate an activating event themselves or stage content so that a subsequent legitimate user action or automated process activates a workflow that processes it. Activation mechanisms may respond to incoming messages, ticket submissions, document updates, user requests, or scheduled processing.


  Adversaries may identify these mechanisms through [Activation Triggers](/techniques/AML.T0084.002), including the monitored resources, activation keywords, and conditions that initiate agent processing. They may also use [Probe AI Agent Trigger Channels](/techniques/AML.T0006.003) to identify externally reachable inputs that invoke agent activity. They may then craft an input or perform an action that satisfies the identified activation conditions.


  Adversaries may use the same content to activate an AI workflow and deliver malicious instructions. This can allow an external submitter to influence an agent operating with tools and permissions the submitter cannot access directly.[[clinejection]]


  Adversaries may combine activation with [LLM Prompt Injection: Indirect](/techniques/AML.T0051.001) by embedding instructions in the event-associated content. Content may also have been staged earlier through [Prompt Infiltration via Public-Facing Application](/techniques/AML.T0093). The activated workflow determines which content the agent processes and which tools and permissions are available during execution.'
references:
- id: clinejection
  title: Clinejection - Compromising Cline's Production Releases just by Prompting an Issue Triager
  url: https://adnanthekhan.com/posts/clinejection
created-date: '2026-12-23'
modified-date: '2026-12-23'
platforms:
- Agentic AI
- Cyber
id: AML.T0157
maturity: Realized
uuid: f7b96ad2-72ff-53a0-9560-ad11e4e99837
object-type: technique

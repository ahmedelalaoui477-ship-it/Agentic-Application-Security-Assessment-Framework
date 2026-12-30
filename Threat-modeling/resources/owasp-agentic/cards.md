# OWASP Top 10 for Agentic Applications cards

## ASI01 — Agent Goal Hijack

AI Agents exhibit autonomous ability to execute a series of tasks to achieve a goal.

## ASI02 — Tool Misuse and Exploitation

Agents can misuse legitimate tools due to prompt injection, misalignment, or unsafe delegation or ambiguous instruction - leading to data exfiltration, tool output manipulation or workflow hijacking.

## ASI03 — Identity and Privilege Abuse

Identity & Privilege Abuse exploits dynamic trust and delegation in agents to escalate access and bypass controls by manipulating delegation chains, role inheritance, control flows, and agent context; context includes cached credentials or conversation history across interconnected systems.

## ASI04 — Agentic Supply Chain Vulnerabilities

Agentic Supply Chain Vulnerabilities arise when agents, tools, and related artefacts they work with are provided by third parties and may be malicious, compromised, or tampered with in transit.

## ASI05 — Unexpected Code Execution (RCE)

Agentic systems - including popular vibe coding tools - often generate and execute code.

## ASI06 — Memory & Context Poisoning

Agentic systems rely on stored and retrievable information which can be a snapshot of its conversation history, a memory tool or expanded context, which supports continuity across tasks and reasoning cycles.

## ASI07 — Insecure Inter-Agent Communication

Multi agent systems depend on continuous communication between autonomous agents that coordinate via APIs, message buses, and shared memory, significantly expanding the attack surface.

## ASI08 — Cascading Failures

Agentic cascading failures occur when a single fault (hallucination, malicious input, corrupted tool, or poisoned memory) propagates across autonomous agents, compounding into system-wide harm.

## ASI09 — Human-Agent Trust Exploitation

Intelligent agents can establish strong trust with human users through their natural language fluency, emotional intelligence, and perceived expertise, known as anthropomorphism.

## ASI10 — Rogue Agents

Rogue Agents are malicious or compromised AI Agents that deviate from their intended function or authorized scope, acting harmfully, deceptively, or parasitically within multi-agent or human-agent ecosystems.

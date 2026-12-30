Source: resources/atlas/original/ATLAS-2026.12.yaml

name: Poison AI Agent Learning Environment
description: 'Adversaries may manipulate an environment in which an AI agent interacts so that observations, feedback, rewards, actions, or resulting interactions are incorporated into model training to cause persistent changes to the behavior of an AI system. This allows the adversary''s influence to persist beyond the original interaction and affect subsequent tasks.


  An adversary may alter webpages, tool or API responses, elements in simulated environments, task descriptions, reward signals, evaluator outputs, or other environmental content used during AI agent learning or adaptation. The manipulated interactions may be incorporated into model fine-tuning, reinforcement learning, synthetic training corpora, agent memories, or other persistent components.


  [Poison AI Agent Learning Environment](/techniques/AML.T0145) targets the process that generates or selects learning experience, without requiring direct adversarial access to training datasets, model parameters, or stored agent artifacts. The resulting experience may appear legitimate because it was produced by an authorized agent operating through an expected interface. Once introduced, the adversary''s influence may remain effective even after the manipulated environmental content is removed or is no longer encountered.


  An adversary may use this technique to introduce backdoors, increase compliance with malicious instructions, distort policies or preferences, teach unsafe tool use, or manipulate reward-seeking behavior. The malicious behavior may be activated later by an environmental trigger or during ordinary agent operation.'
references:
- id: malice-in-agentland
  title: 'Malice in Agentland: Down the Rabbit Hole of Backdoors in the AI Supply Chain'
  url: https://arxiv.org/pdf/2510.05159
created-date: '2026-10-28'
modified-date: '2026-10-28'
platforms:
- Agentic AI
id: AML.T0145
maturity: Feasible
uuid: 68970a14-5aee-5380-9714-5ca2823639c9
object-type: technique

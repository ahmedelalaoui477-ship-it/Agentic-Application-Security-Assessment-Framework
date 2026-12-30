Source: resources/atlas/original/ATLAS-2026.12.yaml

name: Cost Harvesting
description: 'Adversaries may deliberately drive a victim''s AI services beyond normal operating capacity with the intent of increasing the cost of services. This may be achieved via high-volume, low-complexity queries ([Excessive Queries](/techniques/AML.T0034.000)) or low-volume, high-complexity queries ([Resource-Intensive Queries](/techniques/AML.T0034.001)). In Generative AI or Agentic AI systems, adversarial prompts may be introduced into the model''s context to cause ([Agentic Resource Consumption](/techniques/AML.T0034.002)).


  Unlike resource hijacking, where adversaries may leverage AI resources such as computational, memory, or storage for their own purposes, cost harvesting focuses on resource-centric pressure to a service to ultimately cause financial harm to the victim.


  Cost Harvesting is especially relevant for cloud-hosted, pay-per-use AI/ML platforms (e.g., LLM APIs, generative image services, vision-language pipelines). By manipulating request volume or request complexity, an attacker can:

  - Inflate the victim''s compute or storage consumption, leading to higher operational costs.

  - Trigger autoscaling mechanisms that provision additional resources, further amplifying cost and exposure.

  - Saturate internal queues or GPU/TPU pipelines, causing latency spikes, request throttling, or outright service unavailability for legitimate users.'
references: []
created-date: '2021-05-13'
modified-date: '2026-05-27'
platforms:
- Predictive AI
- Generative AI
- Agentic AI
id: AML.T0034
maturity: Feasible
uuid: 7bbac64e-2b1d-5cb0-a442-bb7573b0a328
object-type: technique

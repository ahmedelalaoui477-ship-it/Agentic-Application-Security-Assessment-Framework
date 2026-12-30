Source: resources/atlas/original/ATLAS-2026.12.yaml

name: Outputs from AI Models
description: 'Adversaries may gather, retain, and organize outputs from an AI model or service as material for subsequent adversarial operations. Systematic selection and aggregation of responses can produce datasets or observations useful for analyzing the target, reproducing its behavior, or developing further attacks.


  Collected material may include predictions and scores, embeddings or other exposed feature representations, generated content, reasoning traces, grades or preference judgments, and model-generated plans or tool calls. Outputs may be acquired directly from inference responses or indirectly from product-generated artifacts and records in which they are embedded or retained.


  [Discover AI Model Outputs](/techniques/AML.T0063) may help adversaries identify available outputs and useful signals before collection. Adversaries may perform [LLM Prompt Crafting](/techniques/AML.T0065) to elicit the outputs they require for follow-on actions. The resulting material may support collection of [Training Data Information from AI Models](/techniques/AML.T0137), [Recover AI Model Internals](/techniques/AML.T0144), or [Replicate Behavior from Model Outputs](/techniques/AML.T0005.001). Adversaries may also use [Centralized AI Service Request Routing](/techniques/AML.T0140), [Indicator Removal](/techniques/AML.T0138), and [AI Service Request Metadata Sanitization](/techniques/AML.T0141) to obscure coordinated collection activity.'
references: []
created-date: '2026-10-28'
modified-date: '2026-10-28'
platforms:
- Predictive AI
- Generative AI
- Agentic AI
id: AML.T0135
maturity: Realized
uuid: 672565dc-5773-5780-8d07-60ebccb63496
object-type: technique

Source: resources/atlas/original/ATLAS-2026.12.yaml

name: Modify AI Model Weights
description: 'Adversaries may directly edit parameter values stored in an AI model artifact to alter its predictions, generated responses, or safety behavior. Targeted values may include weights, biases, embeddings, adapter parameters, and numerical values used to interpret compressed parameters. They may replace selected values or apply targeted mathematical transformations to parameter tensors, producing a modified artifact for subsequent loading or distribution.


  Direct parameter edits can change specific model behaviors while preserving much of its other functionality. Adversaries may apply targeted weight edits to alter factual associations or transform weight matrices to suppress refusal behavior by preventing model components from writing a refusal-associated direction into intermediate representations.[[poisongpt]][[refusal-direction]]'
references:
- id: refusal-direction
  title: Refusal in Language Models Is Mediated by a Single Direction
  url: https://arxiv.org/html/2406.11717v3
- id: poisongpt
  title: 'PoisonGPT: How We Hid a Lobotomized LLM on Hugging Face to Spread Fake News'
  url: https://blog.mithrilsecurity.io/poisongpt-how-we-hid-a-lobotomized-llm-on-hugging-face-to-spread-fake-news/
created-date: '2021-05-13'
modified-date: '2026-11-27'
platforms:
- Predictive AI
- Generative AI
- Agentic AI
id: AML.T0018.000
maturity: Demonstrated
uuid: a1494aa9-35bb-52b4-bd73-15444dc04706
object-type: technique

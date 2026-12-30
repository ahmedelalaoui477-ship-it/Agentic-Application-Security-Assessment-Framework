Source: resources/atlas/original/ATLAS-2026.12.yaml

name: Extract Memorized Data
description: 'Adversaries may elicit and recover sensitive content memorized by a generative AI model during training or fine-tuning. Recovered material may include complete training examples or recognizable portions of text, source code, or images, potentially exposing personal information, private communications, or proprietary material. Recovery may take the form of verbatim reproduction or near-duplicate outputs that reveal specific training content.


  Adversaries may supply partial passages, contextual cues, or repeated and varied inputs that encourage reproduction of memorized content. They may generate and filter candidate outputs or compare them with available reference material to identify likely training examples. Researchers have recovered verbatim training passages through language-model queries, including from production systems,[[scalable-extraction]] and extracted memorized training images from diffusion models.[[diffusion-extraction]]'
references:
- id: extracting-training-data
  title: Extracting Training Data from Large Language Models
  url: https://arxiv.org/abs/2012.07805
- id: scalable-extraction
  title: Scalable Extraction of Training Data from (Production) Language Models
  url: https://arxiv.org/abs/2311.17035
- id: diffusion-extraction
  title: Extracting Training Data from Diffusion Models
  url: https://arxiv.org/abs/2301.13188
created-date: '2026-10-28'
modified-date: '2026-10-28'
platforms:
- Predictive AI
- Generative AI
- Agentic AI
id: AML.T0137.003
maturity: Demonstrated
uuid: 20689421-b927-5c73-9f86-410305d9b458
object-type: technique

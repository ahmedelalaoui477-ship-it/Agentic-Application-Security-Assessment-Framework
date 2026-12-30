Source: resources/atlas/original/ATLAS-2026.12.yaml

name: Poison AI Model
description: 'Adversaries may deliberately train or interfere with the learning of an AI model to introduce malicious behavior or degrade its performance. They may conduct training or finetuning themselves, manipulate the process used to train a target model, introduce poisoned training data, or supply malicious parameter updates to a shared learning process. These actions can cause the model to learn adversary-selected behavior while retaining expected performance on other inputs.


  Adversaries may use poisoned examples, malicious training objectives, or manipulated supervision to influence learned parameters. The resulting behavior may include general performance degradation, targeted errors, suppressed safety responses, or backdoors activated by particular inputs. Adversaries may also optimize components, such as pretrained encoders or teacher models, so that models subsequently built from them inherit malicious behavior.'
references:
- id: nist-adversarial-ai
  title: 'NIST AI 100-2e2025: Adversarial Machine Learning: A Taxonomy and Terminology of Attacks and Mitigations'
  url: https://csrc.nist.gov/pubs/ai/100/2/e2025/final
- id: owasp-data-model-poisoning
  title: OWASP LLM04:2025 - Data and Model Poisoning
  url: https://genai.owasp.org/llmrisk/llm042025-data-and-model-poisoning
created-date: '2026-11-27'
modified-date: '2026-11-27'
platforms:
- Predictive AI
- Generative AI
- Agentic AI
id: AML.T0147
maturity: Realized
uuid: 88645b84-60c7-51e7-8055-92924ca6a46c
object-type: technique

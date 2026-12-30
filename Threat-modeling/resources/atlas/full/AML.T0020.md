Source: resources/atlas/original/ATLAS-2026.12.yaml

name: Training Data Poisoning
description: 'Adversaries may manipulate data used for training or fine-tuning an AI model to influence the resulting model''s behavior. Adversaries may add, remove, or modify data samples; alter labels or annotations; or manipulate feedback and data-collection processes.


  Targeted material may include pretraining examples, instruction-response pairs, or preference judgments used in alignment training. Poisoning may alter sample content while retaining correct labels, introduce incorrect labels or target responses, or corrupt the annotation process used to produce them.[[nist-adversarial-ml]][[owasp-ml-data-poisoning]] Adversaries may also alter preference judgments used in alignment training so that harmful responses are rated more favorably than safe responses.[[poisoned-feedback]]


  Training data poisoning may cause targeted errors, introduce biased or unsafe behavior, degrade model performance, or embed backdoors activated by specific inputs. The resulting behavior may persist in the trained model after the poisoned data is no longer accessible (See [Poison AI Model: Training on Poisoned Data](/techniques/AML.T0147.000)).


  Adversaries may poison data directly after gaining access to a training pipeline, or poisoned datasets may be introduced through [Supply Chain Compromise: Data Repository](/techniques/AML.T0010.002).'
references:
- id: poisoned-feedback
  title: Universal Jailbreak Backdoors from Poisoned Human Feedback
  url: https://proceedings.iclr.cc/paper_files/paper/2024/file/d1e63f4027efc7c44bfc253eafc15a58-Paper-Conference.pdf
- id: nist-adversarial-ml
  title: 'NIST AI 100-2e2025: Adversarial Machine Learning: A Taxonomy and Terminology of Attacks and Mitigations'
  url: https://csrc.nist.gov/pubs/ai/100/2/e2025/final
- id: owasp-ml-data-poisoning
  title: OWASP ML02:2023 - Data Poisoning Attack
  url: https://owasp.org/www-project-machine-learning-security-top-10/docs/ML02_2023-Data_Poisoning_Attack
- id: owasp-data-model-poisoning
  title: OWASP LLM04:2025 - Data and Model Poisoning
  url: https://genai.owasp.org/llmrisk/llm042025-data-and-model-poisoning
created-date: '2021-05-13'
modified-date: '2026-11-27'
platforms:
- Predictive AI
- Generative AI
- Agentic AI
id: AML.T0020
maturity: Realized
uuid: 4f25f684-63f5-5dfa-a286-20dfbd6db4c1
object-type: technique

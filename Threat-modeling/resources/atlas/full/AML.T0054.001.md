Source: resources/atlas/original/ATLAS-2026.12.yaml

name: Model Modification
description: 'Adversaries may modify a large language model''s (LLM) weights or trained components to weaken or remove learned behavioral restrictions. Modified models may comply with requests or perform actions that the original model would ordinarily refuse or constrain. Changes may be incorporated into the model''s weights or applied through separately loaded adapters and may persist across subsequent interactions without requiring jailbreak prompts.


  Adversaries may directly edit model weights without additional training. For example, they may identify a refusal-related direction in the model''s internal representations and modify weight matrices to prevent them from writing to that direction. This approach, commonly called abliteration, can suppress refusal behavior while attempting to preserve the model''s general capabilities.[[single-direction]][[abliteration]]


  Adversaries may also finetune a model to weaken its learned restrictions. Training examples or objectives may encourage compliance with requests the model would ordinarily refuse, discourage refusal responses, or reduce adherence to policies governing its outputs and actions. Finetuning may update the model''s weights directly.[[finetuning-compromises-safety]] Adversaries may also train adapters that weaken learned restrictions when loaded with the model. These adapters may remain separate from the model or be merged into its weights.[[lora]]


  Models modified to reduce learned restrictions may be distributed through public model registries and described as "uncensored," "jailbroken," or "abliterated."[[abliteration]] Such modifications may reduce refusal behavior without eliminating every learned restriction. External moderation, authorization, and other enforcement mechanisms may continue to constrain the modified model''s outputs and actions.'
references:
- id: single-direction
  title: Refusal in Language Models Is Mediated by a Single Direction
  url: https://arxiv.org/abs/2406.11717
- id: abliteration
  title: Uncensor any LLM with abliteration
  url: https://huggingface.co/blog/mlabonne/abliteration
- id: lora
  title: LoRA Fine-tuning Efficiently Undoes Safety Training in Llama 2-Chat 70B
  url: https://arxiv.org/abs/2310.20624
- id: finetuning-compromises-safety
  title: Fine-tuning Aligned Language Models Compromises Safety, Even When Users Do Not Intend To!
  url: https://arxiv.org/abs/2310.03693
created-date: '2026-12-23'
modified-date: '2026-12-23'
platforms:
- Generative AI
- Agentic AI
id: AML.T0054.001
maturity: Realized
uuid: a0d674fc-4bed-5fe2-8288-1bce1b2bb476
object-type: technique

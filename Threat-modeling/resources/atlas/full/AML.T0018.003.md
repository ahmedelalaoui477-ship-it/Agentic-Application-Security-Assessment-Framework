Source: resources/atlas/original/ATLAS-2026.12.yaml

name: Modify AI Model Input/Output Processing
description: 'Adversaries may modify components bundled with an AI model that prepare its inputs or interpret its outputs to change the behavior of the surrounding AI system. Targeted components may include tokenizers, chat templates, image or audio processors, output postprocessors, and label mappings. Compatible software applies the modified processing when it uses the model, allowing adversary-controlled transformations to affect model inputs or downstream results.


  Adversaries may modify chat templates to change message formatting or insert adversary-controlled instructions into the model''s context. Modified template logic may apply these changes conditionally based on message content, influencing how the model interprets and responds to a request.[[chat-template-backdoors]] Adversaries may also modify tokenizer mappings to change the text associated with token identifiers. These changes may alter how input text is encoded or how predicted token identifiers are decoded, causing downstream systems to receive adversary-controlled text in place of the intended output.[[tokenizer-tampering]]


  These components may be stored in separate files or embedded within a model artifact. For example, GGUF artifacts can contain both tokenizer metadata and chat-template logic. Modified processing may therefore accompany the model when it is distributed and remain active across subsequent inference requests.[[chat-template-backdoors]][[tokenizer-tampering]]'
references:
- id: tokenizer-tampering
  title: Tokenizer Tampering
  url: https://www.hiddenlayer.com/research/tokenizer-tampering
- id: chat-template-backdoors
  title: 'Inference-Time Backdoors via Chat Templates: From LLM Supply Chains to Agentic System Compromise'
  url: https://arxiv.org/abs/2602.04653
created-date: '2026-07-31'
modified-date: '2026-11-27'
platforms:
- Predictive AI
- Generative AI
- Agentic AI
id: AML.T0018.003
maturity: Demonstrated
uuid: 426f6a20-2362-5c03-97cb-84019ca850f5
object-type: technique

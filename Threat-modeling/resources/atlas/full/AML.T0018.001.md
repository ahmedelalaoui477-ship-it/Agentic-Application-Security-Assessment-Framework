Source: resources/atlas/original/ATLAS-2026.12.yaml

name: Modify AI Model Architecture
description: 'Adversaries may directly modify an AI model''s architecture in a stored artifact to change the computation performed when the model processes an input. This may include adding, removing, replacing, or reconnecting layers and operators, including preprocessing and postprocessing operations stored as part of the model''s computational graph. Adversaries may also modify architecture definitions or configuration that determines how the runtime constructs that graph.


  Adversaries may insert conditional computation that detects a trigger and substitutes an adversary-selected output. Researchers demonstrated this approach by injecting a neural conditional branch into compiled models, combining a trigger detector with operators that redirect the model''s result.[[deeppayload]]


  Architectural modifications may preserve the original computation for ordinary inputs while activating the added behavior for selected inputs. The modified computation is carried with the artifact and interpreted by the inference runtime.'
references:
- id: deeppayload
  title: 'DeepPayload: Black-box Backdoor Attack on Deep Learning Models through Neural Payload Injection'
  url: https://arxiv.org/abs/2101.06896
created-date: '2021-05-13'
modified-date: '2026-11-27'
platforms:
- Predictive AI
- Generative AI
- Agentic AI
id: AML.T0018.001
maturity: Demonstrated
uuid: 04641d66-7ecd-5b83-a3da-938e11a81254
object-type: technique

Source: resources/atlas/original/ATLAS-2026.12.yaml

name: Triggers in Multimodal Inputs
description: 'Adversaries may place instructions or triggers in one part of a multimodal input to influence the model while staying unnoticed by human reviewers and by defenses that do not inspect all input modalities.


  Multimodal systems jointly process text alongside other modalities, yet many moderation and filtering controls operate mainly on the textual channel. A payload placed in a modality that is not inspected, or is inspected differently from text, is still parsed by the model but can escape detection, allowing it to alter model output or carry a cross-modal prompt injection.


  Examples include instructions placed in an image, audio, or video channel, or carried in file metadata (e.g. EXIF for images, ID3 tags for audio, or document metadata).'
references:
- id: claude-in-chrome-injection
  title: 'Claude in Chrome: Breaking down the injection'
  url: https://labs.zenity.io/post/claude-in-chrome-breaking-down-the-injection
- id: image-hijacks
  title: 'Image Hijacks: Adversarial Images can Control Generative Models at Runtime'
  url: https://icml.cc/virtual/2024/poster/34839
created-date: '2026-09-15'
modified-date: '2026-12-23'
platforms:
- Generative AI
- Agentic AI
id: AML.T0129
maturity: Feasible
uuid: 01f99040-d726-5e8f-ad30-28bdc2d37aa0
object-type: technique

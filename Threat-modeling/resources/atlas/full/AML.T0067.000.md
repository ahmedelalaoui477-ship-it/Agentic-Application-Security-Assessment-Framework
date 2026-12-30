Source: resources/atlas/original/ATLAS-2026.12.yaml

name: Source Attribution
description: 'Adversaries may manipulate source attribution in an AI assistant''s response to make adversary-influenced content appear credible or conceal its origin. Manipulation may affect citations connecting claims to supporting sources or metadata identifying those sources, such as document titles, authors, publication dates, and publisher identities. Adversaries may fabricate references, associate claims with sources that do not support them, falsify source identities, or suppress attribution that would expose adversary-controlled content.


  Instructions embedded in retrieved documents or web content may influence which sources the assistant cites and how it associates those sources with generated claims. Selective citation can make adversary-provided information appear authoritative while excluding conflicting evidence.[[confusedpilot]][[ipi-in-the-wild]] Citation suppression or concealment of source metadata can impede users'' ability to verify claims or identify adversary-controlled sources.[[confusedpilot]]'
references:
- id: confusedpilot
  title: Compromising Enterprise Information Integrity and Confidentiality with Copilot for Microsoft 365
  url: https://arxiv.org/abs/2408.04870v2
- id: ipi-in-the-wild
  title: 'Indirect Prompt Injection in the Wild: An Empirical Study of Prevalence, Techniques, and Objectives'
  url: https://arxiv.org/abs/2604.27202v2
created-date: '2025-03-12'
modified-date: '2026-11-27'
platforms:
- Generative AI
- Agentic AI
id: AML.T0067.000
maturity: Demonstrated
uuid: c89e98ce-f3a5-5351-9d5a-f2d8fd59ba5f
object-type: technique

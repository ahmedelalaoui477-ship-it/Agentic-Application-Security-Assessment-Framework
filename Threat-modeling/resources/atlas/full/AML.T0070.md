Source: resources/atlas/original/ATLAS-2026.12.yaml

name: RAG Poisoning
description: 'Adversaries may inject malicious content into data indexed by a retrieval augmented generation (RAG) system to contaminate a future thread through RAG-based search results. This may be accomplished by placing manipulated documents in a location the RAG indexes (see [Gather RAG-Indexed Targets](/techniques/AML.T0064)).


  The content may be targeted such that it would always surface as a search result for a specific user query. The adversary''s content may include false or misleading information. It may also include prompt injections with malicious instructions, or false RAG entries.'
references: []
created-date: '2025-03-12'
modified-date: '2026-05-27'
platforms:
- Generative AI
- Agentic AI
id: AML.T0070
maturity: Demonstrated
uuid: 5904bab7-d9b6-53fc-91b3-11f0573bbf53
object-type: technique

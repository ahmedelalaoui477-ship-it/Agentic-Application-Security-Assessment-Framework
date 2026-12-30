Source: resources/atlas/original/ATLAS-2026.12.yaml

name: Retrieval Content Crafting
description: 'Adversaries may write content designed to be retrieved by user queries and influence a user of the system in some way. This abuses the trust the user has in the system.


  The crafted content can be combined with a prompt injection. It can also stand alone in a separate document or email. The adversary must get the crafted content into the victim''s database, such as a vector database used in a retrieval augmented generation (RAG) system. This may be accomplished via cyber access, or by abusing the ingestion mechanisms common in RAG systems (see [RAG Poisoning](/techniques/AML.T0070)).


  Large language models may be used as an assistant to aid an adversary in crafting content.'
references: []
created-date: '2025-03-12'
modified-date: '2026-08-31'
platforms:
- Generative AI
- Agentic AI
id: AML.T0066
maturity: Demonstrated
uuid: 0077e3e5-5405-5df5-8731-1085c5b385ae
object-type: technique

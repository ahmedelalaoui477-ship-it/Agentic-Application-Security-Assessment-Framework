Source: resources/atlas/original/ATLAS-2026.12.yaml

name: RAG Databases
description: 'Adversaries may collect sensitive information from data sources that an AI service accesses to retrieve context for its responses. These sources may include document repositories, enterprise search indexes, vector stores, knowledge bases, or other collections used for retrieval-augmented generation (RAG). Retrieved information may expose internal documents, personal information, internal communications, or other records available to the service.


  Adversaries may craft requests or inject instructions that cause the service to retrieve and disclose information beyond the user''s intended task or authorized scope. Collection may involve targeted requests for particular records, repeated queries that reveal different portions of a source, or requests for quotations, citations, and supporting passages. The AI service may disclose source documents directly or incorporate sensitive details into summaries and other generated responses.'
references: []
created-date: '2025-09-30'
modified-date: '2026-10-28'
platforms:
- Generative AI
- Agentic AI
id: AML.T0085.000
maturity: Demonstrated
uuid: ba288685-9038-5a8d-99b2-ae738e39e825
object-type: technique

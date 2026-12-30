Source: resources/atlas/original/ATLAS-2026.12.yaml

name: False RAG Entry Injection
description: "Adversaries may introduce false entries into a victim's retrieval augmented generation (RAG) database. Content designed to be interpreted as a document by the large language model (LLM) used in the RAG system is included in a data source being ingested into the RAG database. When a RAG entry containing the false document is retrieved, the LLM is tricked into treating part of the retrieved content as a false RAG result. \n\nBy including a false RAG document inside of a regular RAG entry, it bypasses data monitoring tools. It also prevents the document from being deleted directly. \n\nThe adversary may use discovered system keywords to learn how to instruct a particular LLM to treat content as a RAG entry. They may be able to manipulate the injected entry's metadata including document title, author, and creation date."
references: []
created-date: '2025-03-12'
modified-date: '2026-05-27'
platforms:
- Generative AI
- Agentic AI
id: AML.T0071
maturity: Demonstrated
uuid: f39e7bd2-bebd-5d04-ba5d-5797764e0db3
object-type: technique

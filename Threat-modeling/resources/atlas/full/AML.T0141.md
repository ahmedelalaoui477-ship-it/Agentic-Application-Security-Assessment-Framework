Source: resources/atlas/original/ATLAS-2026.12.yaml

name: AI Service Request Metadata Sanitization
description: 'Adversaries may remove or replace identifying information in request metadata before submitting requests to an AI service to impede attribution and correlation of coordinated activity. Sanitization may be enforced automatically in clients, relays, aggregators, or centralized routing infrastructure.


  Metadata may include client or device identifiers, session identifiers, account identifiers, client software identifiers, forwarding headers, and attribution markers embedded in request bodies.[[claude-relay-service]] Metadata fields may be sanitized via removal, or replacement with normalized, randomized, or generated values.


  The NSA, CISA, and FBI reported removal of organizational identifiers in industrial-scale distillation campaigns, with indicators including the disappearance of previously consistent metadata and generic or randomized patterns replacing organizational markers.[[cisa]]'
references:
- id: cisa
  title: China-Based Artificial Intelligence Companies Conducting Industrial-Scale Distillation Campaigns Against U.S. AI Companies
  url: https://www.cisa.gov/news-events/cybersecurity-advisories/aa26-251a
- id: claude-relay-service
  title: Claude Relay Service GitHub
  url: https://github.com/wei-shaw/claude-relay-service
created-date: '2026-10-28'
modified-date: '2026-11-27'
platforms:
- Predictive AI
- Generative AI
- Agentic AI
id: AML.T0141
maturity: Realized
uuid: 714a137a-7e4a-517d-9a39-0d179e79734c
object-type: technique

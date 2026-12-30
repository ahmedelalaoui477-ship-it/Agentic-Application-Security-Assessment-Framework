Source: resources/atlas/original/ATLAS-2026.12.yaml

name: Acquire Public AI Artifacts
description: 'Adversaries may search public sources, including cloud storage, public-facing services, and software or data repositories, to identify AI artifacts.

  These AI artifacts may include the software stack used to train and deploy models, training and testing data, model configurations and parameters.

  An adversary will be particularly interested in artifacts hosted by or associated with the victim organization as they may represent what that organization uses in a production environment.

  Adversaries may identify artifact repositories via other resources associated with the victim organization (e.g. [Search Victim-Owned Websites](/techniques/AML.T0003) or [Search Open Technical Databases](/techniques/AML.T0000)).

  These AI artifacts often provide adversaries with details of the AI task and approach.


  AI artifacts can aid in an adversary''s ability to [Replicate AI Model Behavior](/techniques/AML.T0005).

  If these artifacts include pieces of the actual model in production, they can be used to directly [Craft Adversarial Data](/techniques/AML.T0043).

  Acquiring some artifacts requires registration (providing user details such as an email address or name), AWS keys, or written requests, and may require the adversary to [Establish Accounts](/techniques/AML.T0021).


  Artifacts might be hosted on victim-controlled infrastructure, providing the victim with some information on who has accessed that data.'
references: []
created-date: '2021-05-13'
modified-date: '2026-05-27'
platforms:
- Predictive AI
- Generative AI
- Agentic AI
id: AML.T0002
maturity: Realized
uuid: a8393765-c78b-5bd3-8f92-74579e8f5a9f
object-type: technique

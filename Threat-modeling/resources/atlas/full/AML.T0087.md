Source: resources/atlas/original/ATLAS-2026.12.yaml

name: Gather Victim Identity Information
description: 'Adversaries may gather information about the victim''s identity that can be used during targeting. Information about identities may include a variety of details, including personal data (ex: employee names, email addresses, photos, etc.) as well as sensitive details such as credentials or multi-factor authentication (MFA) configurations.


  Adversaries may gather this information in various ways, such as direct elicitation, [Search Victim-Owned Websites](/techniques/AML.T0003), or via leaked information on the black market.


  Adversaries may use the gathered victim data to Create Deepfakes and impersonate them in a convincing manner. This may create opportunities for adversaries to [Establish Accounts](/techniques/AML.T0021) under the impersonated identity, or allow them to perform convincing [Phishing](/techniques/AML.T0052) attacks.'
references: []
created-date: '2025-10-31'
modified-date: '2026-05-27'
platforms:
- Cyber
attack-reference:
  id: T1589
  url: https://attack.mitre.org/techniques/T1589/
id: AML.T0087
maturity: Realized
uuid: c9f8f4b0-e377-55b1-bad3-aa5f13389216
object-type: technique

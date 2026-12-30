Source: resources/atlas/original/ATLAS-2026.12.yaml

name: Masquerading
description: 'Adversaries may attempt to manipulate features of their artifacts to make them appear legitimate or benign to users and/or security tools. Masquerading occurs when the name or location of an object, legitimate or malicious, is manipulated or abused for the sake of evading defenses and observation. This may include manipulating file metadata, tricking users into misidentifying the file type, and giving legitimate task or service names.


  In public artifact registries such as HuggingFace, adversaries may reclaim or recreate a previously trusted namespace or path after it is deleted or renamed. Systems that resolve stale, unpinned identifiers may then retrieve adversary-controlled artifacts that appear to be the originally trusted artifact.'
references: []
created-date: '2025-04-14'
modified-date: '2026-07-31'
platforms:
- Cyber
attack-reference:
  id: T1036
  url: https://attack.mitre.org/techniques/T1036/
id: AML.T0074
maturity: Realized
uuid: f2826909-8806-54da-829d-1159a3526332
object-type: technique

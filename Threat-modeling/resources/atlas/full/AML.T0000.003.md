Source: resources/atlas/original/ATLAS-2026.12.yaml

name: Scan Databases
description: "Adversaries may search public internet-scan services to identify a victim's exposed AI infrastructure. These services, such as Shodan and Censys, continuously scan the internet and publish the active IP addresses, hostnames, open ports, and service banners, which adversaries can query without interacting with the target directly. \n\nInformation gathered this way may also reveal candidates for follow-on [Active Scanning](/techniques/AML.T0006) to confirm that services remain reachable, to probe for misconfigurations or unauthorized endpoints. It may also inform later initial access attempts such as [Exploit Public-Facing Application](/techniques/AML.T0049). Unlike [Active Scanning](/techniques/AML.T0006), this technique relies on third-party scan data and involves no direct interaction with the victim system."
references: []
created-date: '2026-09-15'
modified-date: '2026-09-15'
platforms:
- Cyber
attack-reference:
  id: T1596.005
  url: https://attack.mitre.org/techniques/T1596/005/
id: AML.T0000.003
maturity: Realized
uuid: d4e7d62e-97f5-54f5-b2a5-3fd8633ece96
object-type: technique

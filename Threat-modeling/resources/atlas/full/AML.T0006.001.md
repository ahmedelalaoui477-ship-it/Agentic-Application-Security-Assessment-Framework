Source: resources/atlas/original/ATLAS-2026.12.yaml

name: Query Platform Metadata APIs
description: "Adversaries may query documented or undocumented APIs in agentic SaaS hosting platforms to uncover agentic targets. SaaS and agentic platforms can expose provider control-plane or identity APIs that return tenant, environment, or deployment information IDs, including for resources that are misconfigured or unintentionally accessible by unauthenticated users. \n\nAttackers have been seen abusing this type of functionality to perform information gathering on SaaS platforms, for example via AADInternals' OSINT page, an OSINT online tool showcasing an undocumented API reconnaissance method for Entra ID. This undocumented Power Platform API could be used to uncover environment IDs, which may subsequently be used to scan for public agents. Following the identified abuse, required authentication was added to the tool."
references: []
created-date: '2026-09-15'
modified-date: '2026-09-15'
platforms:
- Cyber
id: AML.T0006.001
maturity: Feasible
uuid: 7f1b15fc-619d-596d-9c39-249ce70ebdee
object-type: technique

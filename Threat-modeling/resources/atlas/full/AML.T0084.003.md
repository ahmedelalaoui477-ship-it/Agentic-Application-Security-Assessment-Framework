Source: resources/atlas/original/ATLAS-2026.12.yaml

name: Call Chains
description: 'Adversaries may extract call chains from AI agent configurations, which can reveal potential targets for remote code execution (RCE) or other vulnerabilities. Vulnerable call chains often connect user inputs or LLM outputs to an execution sink (e.g. exec, eval, os.popen). The vulnerabilities may be later exploited via [LLM Prompt Injection](/techniques/AML.T0051).


  Adversaries may systematically identify potentially vulnerable call chains present in LLM frameworks, then scan for applications that are configured to use these call chains for targeting [[arxiv]].'
references:
- id: arxiv
  title: '[2309.02926] Demystifying RCE Vulnerabilities in LLM-Integrated Apps'
  url: https://arxiv.org/abs/2309.02926
created-date: '2026-03-30'
modified-date: '2026-05-27'
platforms:
- Agentic AI
id: AML.T0084.003
maturity: Demonstrated
uuid: a1bfff2c-02a5-5104-b2bb-8def8acf1255
object-type: technique

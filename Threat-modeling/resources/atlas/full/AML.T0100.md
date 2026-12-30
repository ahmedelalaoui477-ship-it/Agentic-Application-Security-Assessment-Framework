Source: resources/atlas/original/ATLAS-2026.12.yaml

name: AI Agent Clickbait
description: 'Adversaries may craft deceptive content designed to bait computer-using AI agents or AI web browsers and tools into taking unintended actions, such as clicking buttons, copying code, downloading files, or navigating to specific web pages. These attacks exploit the agent''s interpretation of UI content, visual cues, and natural language embedded in processed artifacts, such as a website or a document, and aim at the agent''s decision process rather than a human reader''s.


  Adversaries may present an action as a necessary step to complete the user''s task, such as passing a CAPTCHA to access requested information. The lure may combine visible interface elements with instructions hidden from human users but accessible to the agent when it processes the page. These instructions may claim that a verification step is designed for AI agents and can be completed on the user''s behalf, encouraging the agent to proceed rather than request human assistance.[[scamlexity]]


  When successful, AI Agent Clickbait can lead the victim''s agent to inadvertently download malicious files, copy and execute malicious code on the user''s operating system, or perform data exfiltration. The deceptive content may incorporate an [LLM Prompt Injection: Indirect](/techniques/AML.T0051.001), which can influence or manipulate the victim''s agent in adversary-controlled ways.'
references:
- id: scamlexity
  title: We Put Agentic AI Browsers to the Test - They Clicked, They Paid, They Failed
  url: https://www.guard.io/labs/scamlexity-we-put-agentic-ai-browsers-to-the-test-they-clicked-they-paid-they-failed
created-date: '2025-11-25'
modified-date: '2026-11-27'
platforms:
- Agentic AI
id: AML.T0100
maturity: Demonstrated
uuid: bd74bd28-20ce-5f69-972e-0afe627b7147
object-type: technique

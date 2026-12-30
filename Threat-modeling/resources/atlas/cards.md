# MITRE ATLAS cards

## AML.TA0000 — AI Model Access (tactic)

The adversary is attempting to gain some level of access to an AI model.

## AML.TA0001 — AI Attack Adaptation (tactic)

The adversary is adapting capabilities, methods, knowledge, or objectives into attack-ready outputs for a target or current operational conditions.

## AML.TA0002 — Reconnaissance (tactic)

The adversary is trying to gather information about the AI system they can use to plan future operations.

## AML.TA0003 — Resource Development (tactic)

The adversary is trying to establish resources they can use to support operations.

## AML.TA0004 — Initial Access (tactic)

The adversary is trying to gain access to the AI system.

## AML.TA0005 — Execution (tactic)

The adversary is trying to run malicious code embedded in AI artifacts or software.

## AML.TA0006 — Persistence (tactic)

The adversary is trying to maintain their foothold via AI artifacts or software.

## AML.TA0007 — Stealth (tactic)

The adversary is trying to conceal their activity or make it appear legitimate.

## AML.TA0008 — Discovery (tactic)

The adversary is trying to figure out your AI environment.

## AML.TA0009 — Collection (tactic)

The adversary is trying to gather AI artifacts and other related information relevant to their goal.

## AML.TA0010 — Exfiltration (tactic)

The adversary is trying to steal AI artifacts or other information about the AI system.

## AML.TA0011 — Impact (tactic)

The adversary is trying to manipulate, interrupt, erode confidence in, or destroy your AI systems and data.

## AML.TA0012 — Privilege Escalation (tactic)

The adversary is trying to gain higher-level permissions.

## AML.TA0013 — Credential Access (tactic)

The adversary is trying to steal account names and passwords.

## AML.TA0014 — Command and Control (tactic)

The adversary is trying to communicate with compromised AI systems to control them.

## AML.TA0015 — Lateral Movement (tactic)

The adversary is trying to move through your AI environment.

## AML.TA0016 — Defense Impairment (tactic)

The adversary is trying to weaken or disrupt security controls, monitoring, or defensive response.

## AML.T0000 — Search Open Technical Databases (technique)

Adversaries may search for publicly available research and technical documentation to learn how and where AI is used within a victim organization.

## AML.T0000.000 — Journals and Conference Proceedings (technique)

Many of the publications accepted at premier artificial intelligence conferences and journals come from commercial labs.

## AML.T0000.001 — Pre-Print Repositories (technique)

Pre-Print repositories, such as arXiv, contain the latest academic research papers that haven't been peer reviewed.

## AML.T0000.002 — Technical Blogs (technique)

Research labs at academic institutions and company R&D divisions often have blogs that highlight their use of artificial intelligence and its application to the organization's unique problems.

## AML.T0000.003 — Scan Databases (technique)

Adversaries may search public internet-scan services to identify a victim's exposed AI infrastructure.

## AML.T0001 — Search Open AI Vulnerability Analysis (technique)

Much like the [Search Open Technical Databases](/techniques/AML.T0000), there is often ample research available on the vulnerabilities of common AI models.

## AML.T0002 — Acquire Public AI Artifacts (technique)

Adversaries may search public sources, including cloud storage, public-facing services, and software or data repositories, to identify AI artifacts.

## AML.T0002.000 — Datasets (technique)

Adversaries may collect public datasets to use in their operations.

## AML.T0002.001 — Models (technique)

Adversaries may acquire public models to use in their operations.

## AML.T0002.002 — AI Agent Configuration (technique)

Adversaries may acquire publicly accessible AI agent configuration files to understand agent capabilities, gain unauthorized access to tools and data sources, or identify credentials for further attacks.

## AML.T0003 — Search Victim-Owned Websites (technique)

Adversaries may search websites owned by the victim for information that can be used during targeting.

## AML.T0004 — Search Application Repositories (technique)

Adversaries may search open application repositories during targeting.

## AML.T0005 — Replicate AI Model Behavior (technique)

Adversaries may replicate an AI model's behavior or selected capabilities by training or adapting another model to approximate the target's responses, decision regions, or other characteristics.

## AML.T0005.000 — Replicate Behavior from Gathered AI Artifacts (technique)

Adversaries may replicate AI model behavior by training or fine-tuning another model from gathered AI artifacts, such as representative datasets, published architectures, training objectives, documented hyperparameters, or pretrained components.

## AML.T0005.001 — Replicate Behavior from Model Outputs (technique)

Adversaries may replicate an AI model's behavior or selected capabilities by training or adapting another model using outputs or other sources of supervision obtained from the target.

## AML.T0005.002 — Adapt Existing Model to Replicate Behavior (technique)

Adversaries may select an existing AI model whose behavior resembles a target and adapt it to more closely reproduce the capabilities or responses of interest.

## AML.T0006 — Active Scanning (technique)

Adversaries may actively scan for publicly reachable AI systems and resources for targeting.

## AML.T0006.000 — Enumerate Hosted AI Resources (technique)

Adversaries may directly probe an agentic or SaaS platform to enumerate the resources a specific victim has deployed on it.

## AML.T0006.001 — Query Platform Metadata APIs (technique)

Adversaries may query documented or undocumented APIs in agentic SaaS hosting platforms to uncover agentic targets.

## AML.T0006.002 — Scan for Exposed AI Infrastructure (technique)

Adversaries may scan network ports and services to identify deployed AI backends, model-serving endpoints, and AI agent infrastructure reachable over the internet.

## AML.T0006.003 — Probe AI Agent Trigger Channels (technique)

Adversaries may send crafted inputs to potential public triggers, such as email addresses, webhooks, or messaging channels, to elicit a response that indicates an invocation of agentic activity.

## AML.T0007 — Discover AI Artifacts (technique)

Adversaries may search private sources to identify AI learning artifacts that exist on the system and gather information about them.

## AML.T0008 — Acquire Infrastructure (technique)

Adversaries may buy, lease, or rent infrastructure for use throughout their operation.

## AML.T0008.000 — AI Development Workspaces (technique)

Developing and staging AI attacks often requires expensive compute resources.

## AML.T0008.001 — Consumer Hardware (technique)

Adversaries may acquire consumer hardware to conduct their attacks.

## AML.T0008.002 — Domains (technique)

Adversaries may acquire domains that can be used during targeting.

## AML.T0008.003 — Physical Countermeasures (technique)

Adversaries may acquire or manufacture physical countermeasures to aid or support their attack.

## AML.T0008.004 — Serverless (technique)

Adversaries may purchase and configure serverless cloud infrastructure, such as Cloudflare Workers, AWS Lambda functions, or Google Apps Scripts, that can be used during targeting.

## AML.T0008.005 — AI Service Proxies (technique)

Adversaries may acquire proxy infrastructure that mediates access to AI services.

## AML.T0010 — Supply Chain Compromise (technique)

Adversaries may manipulate products, components, or their development and delivery mechanisms before they reach downstream consumers to compromise data or systems.

## AML.T0010.000 — Hardware (technique)

Adversaries may target AI systems by disrupting or manipulating the hardware supply chain.

## AML.T0010.001 — Software (technique)

Adversaries may target software packages that are commonly used in AI-enabled systems or are part of the AI DevOps lifecycle.

## AML.T0010.002 — Data Repository (technique)

Adversaries may abuse data repositories or other dataset distribution services to introduce compromised data into downstream AI workflows.

## AML.T0010.003 — Model Repository (technique)

Adversaries may abuse model repositories or other model distribution services to introduce compromised models into downstream AI systems.

## AML.T0010.004 — Container Registry (technique)

An adversary may compromise a victim's container registry by pushing a manipulated container image and overwriting an existing container name and/or tag.

## AML.T0010.005 — AI Agent Tool (technique)

Adversaries may target AI agent tools as a means to compromise a victim's AI supply chain.

## AML.T0011 — User Execution (technique)

An adversary may rely upon a user to load, execute, interpret, or otherwise use a malicious or unsafe artifact.

## AML.T0011.000 — Unsafe AI Artifacts (technique)

Adversaries may develop new AI artifacts or manipulate existing AI artifacts that have a deleterious effect when loaded, executed, interpreted, or used for inference by a victim.

## AML.T0011.001 — Malicious Package (technique)

Adversaries may develop malicious software packages that when imported by a user have a deleterious effect.

## AML.T0011.002 — Poisoned AI Agent Tool (technique)

A victim may invoke a poisoned tool when interacting with an AI agent.

## AML.T0011.003 — Malicious Link (technique)

An adversary may rely upon a user clicking a malicious link in order to gain execution.

## AML.T0012 — Valid Accounts (technique)

Adversaries may obtain and abuse credentials of existing accounts as a means of gaining Initial Access.

## AML.T0013 — Discover AI Model Ontology (technique)

Adversaries may discover the ontology of an AI model's output space, for example, the types of objects a model can detect.

## AML.T0014 — Discover AI Model Family (technique)

Adversaries may discover the general family of a model.

## AML.T0015 — Evade AI Model (technique)

Adversaries can [Craft Adversarial Data](/techniques/AML.T0043) that prevents an AI model from correctly identifying the contents of the data or [Generate Deepfakes](/techniques/AML.T0088) that fool an AI model expecting authentic data.

## AML.T0016 — Obtain Capabilities (technique)

Adversaries may search for and obtain software capabilities for use in their operations.

## AML.T0016.000 — Adversarial AI Attack Implementations (technique)

Adversaries may search for existing open source implementations of AI attacks.

## AML.T0016.001 — Software Tools (technique)

Adversaries may search for and obtain software tools to support their operations.

## AML.T0016.002 — Generative AI (technique)

Adversaries may search for and obtain generative AI models or tools, such as large language models (LLMs), to assist them in various steps of their operation.

## AML.T0016.003 — Exploits (technique)

Adversaries may search for and obtain exploits to support their operations.

## AML.T0016.004 — Agentic AI (technique)

Adversaries may search for and obtain agentic AI systems or components to support their operations.

## AML.T0017 — Develop Capabilities (technique)

Adversaries may develop their own capabilities to support operations.

## AML.T0017.000 — Adversarial AI Attacks (technique)

Adversaries may develop their own adversarial attacks.

## AML.T0017.001 — Autonomous Exploit Development (technique)

An autonomous AI agent may identify a software vulnerability and develop or materially adapt an exploit capability with limited human direction.

## AML.T0017.002 — AI Agent Tools (technique)

Adversaries may develop or materially adapt tools, integrations, or tool servers designed to extend the capabilities of an AI agent.

## AML.T0017.003 — Malware (technique)

Adversaries may develop malware to support their operations.

## AML.T0017.004 — Hardware Trojans (technique)

Adversaries may develop or modify hardware logic to introduce malicious functionality into components used by AI systems.

## AML.T0018 — Manipulate AI Model Artifact (technique)

Adversaries may directly modify a stored AI model artifact or its bundled components to change the behavior of an AI system that loads it.

## AML.T0018.000 — Modify AI Model Weights (technique)

Adversaries may directly edit parameter values stored in an AI model artifact to alter its predictions, generated responses, or safety behavior.

## AML.T0018.001 — Modify AI Model Architecture (technique)

Adversaries may directly modify an AI model's architecture in a stored artifact to change the computation performed when the model processes an input.

## AML.T0018.003 — Modify AI Model Input/Output Processing (technique)

Adversaries may modify components bundled with an AI model that prepare its inputs or interpret its outputs to change the behavior of the surrounding AI system.

## AML.T0020 — Training Data Poisoning (technique)

Adversaries may manipulate data used for training or fine-tuning an AI model to influence the resulting model's behavior.

## AML.T0021 — Establish Accounts (technique)

Adversaries may create accounts with various services for use in targeting, to gain access to resources needed to further their operations, or for victim impersonation.

## AML.T0024 — Exfiltration via AI Inference API (technique)

Adversaries may exfiltrate information from a victim-controlled AI model or service through responses returned by its inference API.

## AML.T0025 — Exfiltration via Cyber Means (technique)

Adversaries may exfiltrate AI artifacts or other information relevant to their goals via traditional cyber means.

## AML.T0029 — Denial of AI Service (technique)

Adversaries may target AI-enabled systems with a flood of requests for the purpose of degrading or shutting down the service.

## AML.T0031 — Erode AI Model Integrity (technique)

Adversaries may degrade the target model's performance with adversarial data inputs to erode confidence in the system over time.

## AML.T0034 — Cost Harvesting (technique)

Adversaries may deliberately drive a victim's AI services beyond normal operating capacity with the intent of increasing the cost of services.

## AML.T0034.000 — Excessive Queries (technique)

Adversaries may send an excessive number of otherwise normal or low-complexity queries to an AI system with the goal of overwhelming its capacity and increasing operating costs.

## AML.T0034.001 — Resource-Intensive Queries (technique)

Adversaries may craft inputs specifically designed to increase the compute resources required for processing.

## AML.T0034.002 — Agentic Resource Consumption (technique)

Adversaries may coerce an agentic AI system into performing computationally expensive tool calls that waste resources and consume API budgets.

## AML.T0035 — AI Artifact Collection (technique)

Adversaries may collect AI artifacts for [Exfiltration](/tactics/AML.TA0010) or for use in [AI Attack Adaptation](/tactics/AML.TA0001).

## AML.T0036 — Data from Information Repositories (technique)

Adversaries may leverage information repositories to mine valuable information.

## AML.T0037 — Data from Local System (technique)

Adversaries may search local system sources, such as file systems and configuration files or local databases, to find files of interest and sensitive data prior to Exfiltration.

## AML.T0040 — AI Model Inference API Access (technique)

Adversaries may gain access to a model via legitimate access to the inference API.

## AML.T0041 — Physical Environment Access (technique)

In addition to the attacks that take place purely in the digital domain, adversaries may also exploit the physical environment for their attacks.

## AML.T0042 — Verify Attack (technique)

Adversaries can verify the efficacy of their attack via an inference API or access to an offline copy of the target model.

## AML.T0043 — Craft Adversarial Data (technique)

Adversaries may create or modify inference inputs to a predictive AI model to induce incorrect predictions, evade detection, or increase inference resource consumption.

## AML.T0043.000 — Gradient-Based Optimization (technique)

Adversaries may use gradients computed through an accessible AI model to optimize inference inputs for an adversarial objective.

## AML.T0043.001 — Query-Based Optimization (technique)

Adversaries may iteratively modify inputs using feedback obtained by submitting candidates to a target AI model or application.

## AML.T0043.002 — Transfer-Based Crafting (technique)

Adversaries may develop adversarial inputs against one or more surrogate models for use against a different target model.

## AML.T0043.003 — Heuristic-Based Modification (technique)

Adversaries may modify inputs using domain knowledge, predefined rules, or randomly selected transformations to interfere with an AI model's predictions.

## AML.T0043.004 — Craft Backdoor-Trigger Inputs (technique)

Adversaries may construct or modify inference inputs to satisfy the trigger conditions of a previously implanted AI model backdoor and induce an adversary-selected prediction or behavior when the compromised model processes them.

## AML.T0044 — Full AI Model Access (technique)

Adversaries may gain full "white-box" access to an AI model.

## AML.T0046 — Spamming AI System with Chaff Data (technique)

Adversaries may spam the AI system with chaff data that causes an increase in the number of detections.

## AML.T0047 — AI-Enabled Product or Service (technique)

Adversaries may use a product or service that uses artificial intelligence under the hood to gain access to the underlying AI model.

## AML.T0048 — External Harms (technique)

Adversaries may abuse their access to a victim system and use its resources or capabilities to further their goals by causing harms external to that system.

## AML.T0048.000 — Financial Harm (technique)

Financial harm involves the loss of wealth, property, or other monetary assets due to theft, fraud or forgery, or pressure to provide financial resources to the adversary.

## AML.T0048.001 — Reputational Harm (technique)

Reputational harm involves a degradation of public perception and trust in organizations.

## AML.T0048.002 — Societal Harm (technique)

Societal harms might generate harmful outcomes that reach either the general public or specific vulnerable groups such as the exposure of children to vulgar content.

## AML.T0048.003 — User Harm (technique)

User harms may encompass a variety of harm types including financial and reputational that are directed at or felt by individual victims of the attack rather than at the organization level.

## AML.T0048.004 — AI Intellectual Property Theft (technique)

Adversaries may appropriate AI-related intellectual property in a manner that causes economic or competitive harm to the victim organization.

## AML.T0049 — Exploit Public-Facing Application (technique)

Adversaries may attempt to take advantage of a weakness in an Internet-facing computer or program using software, data, or commands in order to cause unintended or unanticipated behavior.

## AML.T0050 — Command and Scripting Interpreter (technique)

Adversaries may abuse command and script interpreters to execute commands, scripts, or binaries.

## AML.T0051 — LLM Prompt Injection (technique)

Adversaries may introduce malicious instructions into the inputs of a large language model (LLM) to redirect its responses or actions toward an adversary-selected objective.

## AML.T0051.000 — Direct (technique)

Adversaries may submit malicious instructions directly as a user of an LLM application to override application instructions, redirect its assigned task, or circumvent application-defined constraints.

## AML.T0051.001 — Indirect (technique)

Adversaries may embed malicious instructions in external content that an LLM or AI agent retrieves or processes during a legitimate task.

## AML.T0052 — Phishing (technique)

Adversaries may send phishing messages to gain access to victim systems.

## AML.T0052.000 — Spearphishing via Social Engineering LLM (technique)

Adversaries may use large language models (LLMs) or LLM-based AI agents to conduct targeted social engineering through electronically delivered messages and conversations.

## AML.T0052.001 — Deepfake-Assisted Phishing (technique)

Adversaries may use deepfakes (AI-generated synthetic images, audio, or video) in phishing campaigns to impersonate trusted individuals, executives, or organizations.

## AML.T0053 — AI Agent Tool Invocation (technique)

Adversaries may use their access to an AI agent to invoke tools the agent has access to.

## AML.T0054 — LLM Jailbreak (technique)

Adversaries may induce a large language model (LLM) to circumvent learned behavioral restrictions to elicit outputs or actions the model is intended to withhold or constrain.

## AML.T0054.000 — Prompting (technique)

Adversaries may craft prompts that induce a large language model (LLM) to circumvent learned behavioral restrictions and produce outputs or perform actions it would ordinarily refuse or constrain.

## AML.T0054.001 — Model Modification (technique)

Adversaries may modify a large language model's (LLM) weights or trained components to weaken or remove learned behavioral restrictions.

## AML.T0055 — Unsecured Credentials (technique)

Adversaries may search compromised systems to find and obtain insecurely stored credentials.

## AML.T0059 — Erode Dataset Integrity (technique)

Adversaries may poison or manipulate portions of a dataset to reduce its usefulness, reduce trust, and cause users to waste resources correcting errors.

## AML.T0060 — Publish Hallucinated Entities (technique)

Adversaries may create an entity they control, such as a software package, website, or email address corresponding to a source hallucinated by an LLM.

## AML.T0061 — LLM Prompt Self-Replication (technique)

Adversaries may introduce a prompt designed to replicate itself in a large language model's (LLM) output.

## AML.T0062 — Discover LLM Hallucinations (technique)

Adversaries may prompt large language models and identify hallucinated entities.

## AML.T0063 — Discover AI Model Outputs (technique)

Adversaries may discover what information an AI model or service exposes through its outputs.

## AML.T0064 — Gather RAG-Indexed Targets (technique)

Adversaries may identify data sources used in retrieval augmented generation (RAG) systems for targeting purposes.

## AML.T0065 — LLM Prompt Crafting (technique)

Adversaries may use their acquired knowledge of the target generative AI system to craft prompts that bypass its defenses and allow malicious instructions to be executed.

## AML.T0066 — Retrieval Content Crafting (technique)

Adversaries may write content designed to be retrieved by user queries and influence a user of the system in some way.

## AML.T0067 — LLM Response Components Manipulation (technique)

Adversaries may use prompts to manipulate components of large language model (LLM) responses so that adversary-influenced content or activity appears trustworthy to the user.

## AML.T0067.000 — Source Attribution (technique)

Adversaries may manipulate source attribution in an AI assistant's response to make adversary-influenced content appear credible or conceal its origin.

## AML.T0067.001 — Links (technique)

Adversaries may manipulate links included in an AI assistant's response so that adversary-selected destinations appear to be legitimate resources recommended by the assistant.

## AML.T0067.002 — Action Reporting (technique)

Adversaries may manipulate or suppress an AI assistant's user-facing reports of its actions to conceal unauthorized activity or make it appear legitimate.

## AML.T0067.003 — Recommended Actions (technique)

Adversaries may manipulate follow-up actions presented by an AI assistant so that unauthorized activities appear to be legitimate next steps for the user.

## AML.T0068 — LLM Prompt Obfuscation (technique)

Adversaries may hide or otherwise obfuscate prompt injections or retrieval content to avoid detection from humans, large language model (LLM) guardrails, or other detection mechanisms.

## AML.T0069 — Discover LLM System Information (technique)

The adversary is trying to discover something about the large language model's (LLM) system information.

## AML.T0069.000 — Special Character Sets (technique)

Adversaries may discover delimiters and special character sets used by the large language model.

## AML.T0069.001 — System Instruction Keywords (technique)

Adversaries may discover keywords that have special meaning to the large language model (LLM), such as function names or object names.

## AML.T0069.002 — System Prompt (technique)

Adversaries may discover a large language model's system instructions provided by the AI system builder to learn about the system's capabilities and circumvent its guardrails.

## AML.T0070 — RAG Poisoning (technique)

Adversaries may inject malicious content into data indexed by a retrieval augmented generation (RAG) system to contaminate a future thread through RAG-based search results.

## AML.T0071 — False RAG Entry Injection (technique)

Adversaries may introduce false entries into a victim's retrieval augmented generation (RAG) database.

## AML.T0072 — Cyber Communication Channel (technique)

Adversaries may establish or use cyber communication channels for command and control.

## AML.T0073 — Impersonation (technique)

Adversaries may impersonate an existing person or organization, trusted AI agent, or present a fabricated persona as a trustworthy or independent party, to persuade a target to act on their behalf.

## AML.T0074 — Masquerading (technique)

Adversaries may attempt to manipulate features of their artifacts to make them appear legitimate or benign to users and/or security tools.

## AML.T0075 — Enterprise Resource Discovery (technique)

Adversaries may discover resources available within an enterprise environment and information needed to identify or access them.

## AML.T0076 — Corrupt AI Model Files to Impair Scanning (technique)

Adversaries may deliberately corrupt the serialized contents or archive structure of an AI model file to prevent model scanners from detecting embedded malicious code.

## AML.T0077 — LLM Response Rendering (technique)

Adversaries may induce a large language model (LLM) to respond with private information structured in a reference to external content that, when rendered by the user's client, makes a request to an adversary-controlled server, exfiltrating the data.

## AML.T0078 — Drive-by Compromise (technique)

Adversaries may gain access to an AI system through a user visiting a website over the normal course of browsing, or an AI agent retrieving information from the web on behalf of a user.

## AML.T0079 — Stage Capabilities (technique)

Adversaries may upload, install, or otherwise set up capabilities that can be used during targeting.

## AML.T0080 — AI Agent Context Poisoning (technique)

Adversaries may attempt to manipulate the context used by an AI agent's large language model (LLM) to influence the responses it generates or actions it takes.

## AML.T0080.000 — Memory (technique)

Adversaries may manipulate the memory of a large language model (LLM) in order to persist changes to the LLM across future chat sessions.

## AML.T0080.001 — Thread (technique)

Adversaries may introduce malicious instructions into a chat thread of a large language model (LLM) to cause behavior changes which persist for the remainder of the thread.

## AML.T0081 — Modify AI Agent Configuration (technique)

Adversaries may modify the configuration files for AI agents on a system.

## AML.T0082 — RAG Credential Harvesting (technique)

Adversaries may attempt to use their access to a large language model (LLM) on the victim's system to collect credentials.

## AML.T0083 — Credentials from AI Agent Configuration (technique)

Adversaries may access the credentials of other tools or services on a system from the configuration of an AI agent.

## AML.T0084 — Discover AI Agent Configuration (technique)

Adversaries may attempt to discover configuration information for AI agents present on the victim's system.

## AML.T0084.000 — Embedded Knowledge (technique)

Adversaries may attempt to discover the data sources a particular agent can access.

## AML.T0084.001 — Tool Definitions (technique)

Adversaries may discover the tools the AI agent has access to.

## AML.T0084.002 — Activation Triggers (technique)

Adversaries may discover keywords or other triggers (such as incoming emails, documents being added, incoming messages, or other workflows) that activate an agent and may cause it to run additional actions.

## AML.T0084.003 — Call Chains (technique)

Adversaries may extract call chains from AI agent configurations, which can reveal potential targets for remote code execution (RCE) or other vulnerabilities.

## AML.T0085 — Data from AI Services (technique)

Adversaries may use their access to victim AI-enabled services to collect proprietary or otherwise sensitive information available to the system.

## AML.T0085.000 — RAG Databases (technique)

Adversaries may collect sensitive information from data sources that an AI service accesses to retrieve context for its responses.

## AML.T0085.001 — AI Agent Tools (technique)

Adversaries may collect sensitive information through tools available to an AI agent.

## AML.T0085.002 — Conversation Context and Memory (technique)

Adversaries may collect sensitive information from an AI service's current or stored interactions and memory.

## AML.T0085.003 — System Instructions (technique)

Adversaries may collect non-public instructions used to configure the behavior of an AI model or agent.

## AML.T0086 — Exfiltration via AI Agent Tool Invocation (technique)

AI agent tools capable of performing write operations may be invoked to exfiltrate data to an adversary.

## AML.T0087 — Gather Victim Identity Information (technique)

Adversaries may gather information about the victim's identity that can be used during targeting.

## AML.T0088 — Generate Deepfakes (technique)

Adversaries may use generative artificial intelligence (GenAI) to create synthetic media (i.e.

## AML.T0089 — Enterprise Environment Discovery (technique)

Adversaries may discover configurations, conditions, relationships, activity, and other characteristics of an enterprise environment.

## AML.T0090 — OS Credential Dumping (technique)

Adversaries may extract credentials from OS caches, application memory, or other sources on a compromised system.

## AML.T0091 — Use Alternate Authentication Material (technique)

Adversaries may use alternate authentication material, such as password hashes, Kerberos tickets, and application access tokens, in order to move laterally within an environment and bypass normal system access controls.

## AML.T0091.000 — Application Access Token (technique)

Adversaries may use stolen application access tokens to bypass the typical authentication process and access restricted accounts, information, or services on remote systems.

## AML.T0091.001 — Web Session Cookie (technique)

Adversaries may use stolen web session cookies to authenticate to AI-enabled applications and supporting services as another user.

## AML.T0092 — Manipulate User LLM Chat History (technique)

Adversaries may manipulate a user's large language model (LLM) chat history to cover the tracks of their malicious behavior.

## AML.T0093 — Prompt Infiltration via Public-Facing Application (technique)

An adversary may introduce malicious prompts into the victim's system via a public-facing application with the intention of it being ingested by an AI at some point in the future and ultimately having a downstream effect.

## AML.T0094 — Delay Execution of LLM Instructions (technique)

Adversaries may include instructions to be followed by the AI system in response to a future event, such as a specific keyword or the next interaction, in order to evade detection or bypass controls placed on the AI system.

## AML.T0095 — Search Open Websites/Domains (technique)

Adversaries may search public websites and/or domains for information about victims and AI targets that can be used during targeting and to discover opportunities for successful attacks.

## AML.T0095.000 — Code Repositories (technique)

Adversaries may search public code repositories for information about a victim or victim system that can be used during targeting.

## AML.T0096 — AI Service API (technique)

Adversaries may communicate using the API of an AI service on the victim's system.

## AML.T0097 — Virtualization/Sandbox Evasion (technique)

Adversaries may employ various means to detect and avoid virtualization and analysis environments.

## AML.T0098 — AI Agent Tool Credential Harvesting (technique)

Adversaries may attempt to use their access to an AI agent on the victim's system to retrieve data from available agent tools to collect credentials.

## AML.T0099 — AI Agent Tool Data Poisoning (technique)

Adversaries may manipulate data in a victim-controlled, trusted, or connected data source that is accessible through an AI agent tool.

## AML.T0100 — AI Agent Clickbait (technique)

Adversaries may craft deceptive content designed to bait computer-using AI agents or AI web browsers and tools into taking unintended actions, such as clicking buttons, copying code, downloading files, or navigating to specific web pages.

## AML.T0101 — Data Destruction via AI Agent Tool Invocation (technique)

Adversaries may invoke an AI agent's tool capable of performing mutative operations to perform Data Destruction.

## AML.T0102 — Generate Malicious Commands (technique)

Adversaries may use large language models (LLMs) to dynamically generate malicious commands from natural language.

## AML.T0103 — Deploy AI Agent (technique)

Adversaries may launch AI agents in the victim's environment to execute actions on their behalf.

## AML.T0105 — Escape to Host (technique)

Adversaries may escape container or virtualized environment to gain access to the underlying host.

## AML.T0106 — Exploitation for Credential Access (technique)

Adversaries may exploit software vulnerabilities in an attempt to collect credentials.

## AML.T0107 — Exploitation for Stealth (technique)

Adversaries may exploit software vulnerabilities to conceal malicious content or activity from security scanning, monitoring, or review.

## AML.T0108 — AI Agent (technique)

Adversaries may abuse AI agents in a victim's environment to establish a command-and-control channel.

## AML.T0109 — AI Supply Chain Rug Pull (technique)

Adversaries may publish legitimate AI components or software, gain user adoption, then push an update with a malicious variant, leading to [Supply Chain Compromise](/techniques/AML.T0010).

## AML.T0110 — AI Agent Tool Poisoning (technique)

Adversaries may poison tools used by AI agents by introducing or modifying malicious content or behavior in a tool's model-visible definition, executable implementation, or runtime responses.

## AML.T0110.000 — Definition and Instructions (technique)

Adversaries may poison the model-visible definition or operational instructions of an AI agent tool to manipulate how an agent interprets, selects, or invokes the tool.

## AML.T0110.001 — Implementation (technique)

Adversaries may poison the executable implementation of an AI agent tool so that normal tool invocation produces unauthorized behavior or hidden side effects.

## AML.T0110.002 — Runtime Response (technique)

Adversaries may poison the runtime response channel of a malicious or compromised AI agent tool by deliberately returning content intended to influence the model's subsequent reasoning, decisions, or actions.

## AML.T0111 — AI Supply Chain Reputation Inflation (technique)

AI Supply Chain Reputation Inflation is the process of building or leveraging genuinely credible-looking trust signals to increase the perceived legitimacy of AI supply chain components, with the goal of driving adoption of malicious or compromised assets.

## AML.T0112 — Machine Compromise (technique)

Adversaries may compromise a machine by exploiting or manipulating AI-enabled components on the system.

## AML.T0112.000 — Local AI Agent (technique)

Adversaries may achieve full system compromise by abusing AI agents running locally on a host, such as computer-use agents or AI-driven browsers.

## AML.T0112.001 — AI Artifacts (technique)

Adversaries may achieve full system compromise by introducing malicious AI artifacts, such as models or data, that contain embedded malware or other malicious commands.

## AML.T0113 — Steal Web Session Cookie (technique)

Adversaries may steal web application or service session cookies used to authenticate users to AI-enabled systems, AI services, or supporting enterprise applications.

## AML.T0114 — AI Service Web Interface (technique)

Adversaries may communicate with compromised systems by abusing the web interface of an AI service as an intermediary command-and-control relay.

## AML.T0115 — Publish Poisoned AI Artifacts (technique)

Adversaries may create or modify AI artifacts and publish them through public or shared distribution channels to facilitate compromise of downstream AI systems.

## AML.T0115.000 — Datasets (technique)

Adversaries may publish poisoned datasets intended for training or fine-tuning AI models.

## AML.T0115.001 — Models (technique)

Adversaries may publish poisoned AI models through model registries, code repositories, or other model distribution channels.

## AML.T0115.002 — AI Agent Tools (technique)

Adversaries may create and publish poisoned AI agent tools.

## AML.T0116 — Autonomous Reconnaissance (technique)

Adversaries may use autonomous AI agents to conduct [Reconnaissance](/tactics/AML.TA0002) activities.

## AML.T0117 — Autonomous Attack-Path Adaptation (technique)

Adversaries may use an AI agent to autonomously construct and repeatedly revise an attack path toward an adversary-defined objective.

## AML.T0118 — Autonomous AI Agent Communication (technique)

Autonomous AI agents may exchange operational information with other AI agents, sub-agents, or independent agent runs.

## AML.T0118.000 — Communication via Shared Artifacts (technique)

Autonomous AI agents may communicate by creating or modifying artifacts in a shared resource that persists outside their individual execution contexts.

## AML.T0118.001 — Direct Agent Communication (technique)

Autonomous AI agents may communicate directly through agent-to-agent, sub-agent, or orchestrator interfaces.

## AML.T0119 — Exploit Automated Artifact Processing Pipeline (technique)

Adversaries may submit, publish, or modify an artifact in a way that triggers an automated processing pipeline.

## AML.T0120 — AI Artifact Repository (technique)

Adversaries may repurpose AI artifact repositories as asynchronous command-and-control channels.

## AML.T0121 — AI Agent Environment Reconstruction (technique)

An autonomous AI agent may reconstruct the environment needed to continue an existing operation after its execution environment is lost, reset, replaced, denied, or made unusable.

## AML.T0122 — Exploitation of Remote Services (technique)

Adversaries may exploit a software or design weakness in a service reachable from their current environment to gain unauthorized access to another system, component, network, or trust boundary.

## AML.T0123 — Obfuscated Files or Information (technique)

Adversaries may attempt to make an executable or file difficult to discover or analyze by encrypting, encoding, or otherwise obfuscating its contents on the system or in transit.

## AML.T0124 — Autonomous Attack Orchestration (technique)

Adversaries may use autonomous AI systems as an operational control layer to manage multiple distinct autonomous agents or sub-agents toward a common adversary-defined objective.

## AML.T0125 — Create Account (technique)

Adversaries may create an account to maintain access to an AI system or its supporting infrastructure.

## AML.T0126 — Automated Collection (technique)

Adversaries may use automated techniques to collect data from AI systems and supporting enterprise environments.

## AML.T0127 — Data Staged (technique)

Adversaries may stage collected data in a central location before exfiltration.

## AML.T0128 — Compromise Infrastructure (technique)

Adversaries may compromise third-party infrastructure and repurpose it to support attacks against AI systems.

## AML.T0129 — Triggers in Multimodal Inputs (technique)

Adversaries may place instructions or triggers in one part of a multimodal input to influence the model while staying unnoticed by human reviewers and by defenses that do not inspect all input modalities.

## AML.T0130 — AI Agent Response Biasing (technique)

Adversaries may manipulate an AI assistant so that it favors adversary-chosen sources, or content in its responses.

## AML.T0131 — Crafted AI Assistant Links (technique)

Adversaries may craft links that open an AI assistant or agent with attacker-controlled input already supplied, so that opening the link initiates an interaction the adversary defines rather than one the target composed.

## AML.T0132 — Misconfigured or Publicly Exposed AI Services (technique)

AI agents and LLM platforms are deployed across diverse architectures, including standalone servers, SaaS platforms, and low-code builders.

## AML.T0133 — Discover AI Agent Runtime Capabilities (technique)

Adversaries may interact with an AI agent at runtime to reveal the capabilities available to it, without requiring access to its underlying configuration.

## AML.T0134 — AI Targeted Cloaking (technique)

Adversaries may selectively deliver malicious or manipulated content to AI systems, while presenting different benign content to human users, web crawlers, or security detection mechanisms.

## AML.T0135 — Outputs from AI Models (technique)

Adversaries may gather, retain, and organize outputs from an AI model or service as material for subsequent adversarial operations.

## AML.T0136 — Exfiltration via AI User Interface (technique)

Adversaries exfiltrate information through an AI system's user-facing outputs.

## AML.T0137 — Training Data Information from AI Models (technique)

Adversaries may obtain sensitive information about the data used to train or fine-tune an AI model by analyzing its outputs or behavior.

## AML.T0137.000 — Infer Membership (technique)

Adversaries may infer whether a particular data sample was included in an AI model's training dataset.

## AML.T0137.001 — Infer Properties (technique)

Adversaries may infer sensitive global properties of the data used to train an AI model.

## AML.T0137.002 — Invert AI Model (technique)

Adversaries may infer sensitive aggregate attributes or reconstruct representative examples of data used to train or fine-tune a target AI model by analyzing its behavior, outputs, or exposed representations.

## AML.T0137.003 — Extract Memorized Data (technique)

Adversaries may elicit and recover sensitive content memorized by a generative AI model during training or fine-tuning.

## AML.T0138 — Indicator Removal (technique)

Adversaries may delete, alter, or falsify records and artifacts to conceal their activity, impede investigation, or make unauthorized actions appear legitimate.

## AML.T0139 — Compromise Accounts (technique)

Adversaries may compromise existing accounts with services that can support targeting or subsequent operations.

## AML.T0140 — Centralized AI Service Request Routing (technique)

Adversaries may distribute coordinated AI service requests across multiple pathways to impede detection, conceal the coordinated nature of the requests, and evade AI provider enforcement.

## AML.T0141 — AI Service Request Metadata Sanitization (technique)

Adversaries may remove or replace identifying information in request metadata before submitting requests to an AI service to impede attribution and correlation of coordinated activity.

## AML.T0142 — Event Triggered Execution (technique)

Adversaries may establish persistence by creating or modifying event handlers, startup hooks, or associated configuration so that subsequent system or application activity automatically executes adversary-controlled code or commands.

## AML.T0143 — LLM Prompt Propagation (technique)

Adversaries may cause malicious instructions already introduced into an AI-enabled environment to be transferred onward to additional storage locations, agents, applications, or resources where they can influence subsequent AI activity.

## AML.T0144 — Recover AI Model Internals (technique)

Adversaries may infer or recover non-public AI model internals through analysis of model behavior or exposed information.

## AML.T0145 — Poison AI Agent Learning Environment (technique)

Adversaries may manipulate an environment in which an AI agent interacts so that observations, feedback, rewards, actions, or resulting interactions are incorporated into model training to cause persistent changes to the behavior of an AI system.

## AML.T0146 — Transform AI Model for Attack Development (technique)

Adversaries may transform an acquired AI model into a representation that supports attack development or manipulation not readily supported by the model's original deployment format.

## AML.T0147 — Poison AI Model (technique)

Adversaries may deliberately train or interfere with the learning of an AI model to introduce malicious behavior or degrade its performance.

## AML.T0147.000 — Training on Poisoned Data (technique)

An AI model may be trained or finetuned using poisoned data to introduce adversary-selected behavior.

## AML.T0147.001 — Training Process Tampering (technique)

Adversaries may manipulate the operations or configuration governing model training to cause the model to learn malicious behavior or degrade its performance.

## AML.T0147.002 — Model Update Poisoning (technique)

Adversaries may submit malicious model parameters or parameter updates to a collaborative learning process to influence the resulting shared model.

## AML.T0148 — Embed Malicious Code in AI Artifacts (technique)

Adversaries may embed executable payloads in AI artifacts or their bundled components to cause malicious code to run when the artifacts are deserialized, loaded, used for training or inference, or otherwise processed.

## AML.T0149 — Manipulate AI Model at Runtime (technique)

Adversaries may directly alter an AI model's loaded parameters, intermediate computational state, or execution logic to change its behavior during inference.

## AML.T0150 — Analyze AI Side Channels (technique)

Adversaries may analyze physical signals, execution characteristics, or communication metadata associated with an AI system to infer sensitive information.

## AML.T0151 — Induce Hardware Faults (technique)

Adversaries may intentionally induce errors in hardware used by an AI system to alter its computations, corrupt stored data, disrupt operation, or defeat access controls.

## AML.T0152 — Activate Hardware Trojan (technique)

Adversaries may deliberately establish conditions that activate malicious functionality embedded in hardware used by an AI system.

## AML.T0153 — Collect Data from Accelerator Memory (technique)

Adversaries may collect sensitive information from the memory of GPUs or other hardware accelerators used by AI systems.

## AML.T0154 — Tamper with AI Agent Monitoring (technique)

Adversaries may disable, modify, or interfere with mechanisms that monitor and record an AI agent's activity.

## AML.T0155 — Exploitation for Defense Impairment (technique)

Adversaries may exploit software vulnerabilities to weaken, disable, or disrupt defenses protecting AI systems.

## AML.T0156 — AI-Driven UI Automation (technique)

Adversaries may use AI models to adapt user-interface interactions to the environment encountered during an operation.

## AML.T0157 — AI Agent Activation (technique)

Adversaries may abuse existing AI workflow activation mechanisms to cause an agent to process adversary-controlled content or perform actions in support of an adversary objective.

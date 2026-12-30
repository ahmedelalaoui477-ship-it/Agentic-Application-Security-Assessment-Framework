Source: resources/atlas/original/ATLAS-2026.12.yaml

name: Analyze AI Side Channels
description: 'Adversaries may analyze physical signals, execution characteristics, or communication metadata associated with an AI system to infer sensitive information. Observable signals may be used to identify the AI model or accelerator hardware in use, expose model architecture or parameters, reveal workload activity, or disclose information about inference inputs and outputs.[[drawnapart]]


  Observable side-channel signals may include:

  - **Physical emissions:** Power consumption or electromagnetic emissions produced during model execution. Analysis of these signals may reveal model architecture or numerical parameters.[[mercury]][[barracuda]]

  - **Microarchitectural activity:** Timing variations, memory-access patterns, cache hits and misses, or contention for shared accelerator resources. These observations may reveal another workload''s model or inference activity, including across accelerator partitions.[[behind-bars]]

  - **Interconnect activity:** Contention or performance-counter measurements associated with communication between accelerators. These observations may reveal the applications or workloads being executed.[[nvbleed]]

  - **Inference timing and traffic metadata:** Response times, encrypted packet sizes, and token-streaming patterns. Adversaries may use these observations to infer conversation topics or reconstruct portions of model outputs.[[whisper-leak]][[prompt-echo]]


  Required access depends on the signal. Physical measurements may require physical access or close proximity to a device; shared resource observations may require a co-resident workload; network observations require visibility into the relevant traffic. Adversaries may profile a known model or system to associate observed patterns with sensitive information.


  Side-channel analysis may support [Discover AI Model Family](/techniques/AML.T0014) or [Recover AI Model Internals](/techniques/AML.T0144). Reconstructed responses may also be gathered as [Outputs from AI Models](/techniques/AML.T0135).'
references:
- id: drawnapart
  title: 'DRAWNAPART: A Device Identification Technique based on Remote GPU Fingerprinting'
  url: https://www.ndss-symposium.org/wp-content/uploads/2022-93-paper.pdf
- id: mercury
  title: 'Mercury: An Automated Remote Side-channel Attack to Nvidia Deep Learning Accelerator'
  url: https://arxiv.org/abs/2308.01193
- id: barracuda
  title: 'BarraCUDA: Edge GPUs do Leak DNN Weights'
  url: https://www.usenix.org/conference/usenixsecurity25/presentation/horvath
- id: behind-bars
  title: 'Behind Bars: A Side-Channel Attack on NVIDIA MIG Cache Partitioning Using Memory Barriers'
  url: https://www.usenix.org/conference/usenixsecurity26/presentation/gu-cheng
- id: nvbleed
  title: 'NVBleed: Covert and Side-Channel Attacks on NVIDIA Multi-GPU Interconnect'
  url: https://arxiv.org/abs/2503.17847
- id: whisper-leak
  title: 'Whisper Leak: A novel side-channel attack on remote language models'
  url: https://www.microsoft.com/en-us/security/blog/2025/11/07/whisper-leak-a-novel-side-channel-cyberattack-on-remote-language-models/
- id: prompt-echo
  title: 'From Length to Content: Token-Length Side-Channel Attacks on LLM API Merged Outputs'
  url: https://www.usenix.org/conference/usenixsecurity26/presentation/li-sijia
created-date: '2026-11-27'
modified-date: '2026-11-27'
platforms:
- Predictive AI
- Generative AI
- Agentic AI
- Cyber
- Hardware
id: AML.T0150
maturity: Demonstrated
uuid: 1f3b0fbd-a9c1-5c9e-bba4-b756e5725570
object-type: technique

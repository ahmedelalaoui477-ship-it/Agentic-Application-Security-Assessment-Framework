Source: resources/atlas/original/ATLAS-2026.12.yaml

name: AI-Driven UI Automation
description: 'Adversaries may use AI models to adapt user-interface interactions to the environment encountered during an operation. Adversary-controlled software supplies a model with an operational objective and observations of the current interface, such as screenshots or structured representations of interface elements. The model interprets these observations and generates actions such as clicks, taps, swipes, or text entry.


  The generated actions are executed through available interface control mechanisms and updated interface observations are returned to the model. This feedback loop enables the model to select subsequent actions based on available controls, navigation paths, and the results of previous interactions. It can accommodate differences in interface layouts and intermediate states, reducing reliance on fixed coordinates or predefined interaction sequences.


  Adversaries may use Android Accessibility Services to collect structured interface data and execute model-generated gestures, returning updated interface state to guide subsequent actions.[[promptspy]]'
references:
- id: promptspy
  title: PromptSpy ushers in the era of Android threats using GenAI
  url: https://www.eset.com/blog/en/research/promptspy-ushers-in-era-android-threats-using-genai
created-date: '2026-12-23'
modified-date: '2026-12-23'
platforms:
- Cyber
id: AML.T0156
maturity: Demonstrated
uuid: 826a0147-3d5d-5824-8bbd-10455b462cea
object-type: technique

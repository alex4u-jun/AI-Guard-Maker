# Exhibition Poster — English Translation

**AI Guard | Wonjun Lee | Project Portfolio | 2024–2026**

This file translates the Korean text of the poster I presented at the 2025 invention exhibitions (`포스터자료.pptx`, 8 slides). The poster describes the initial prototype completed in May 2025, not the current core engine. Text that was already in English on the poster is copied as it appears.

## Slide 1 — Title

**Adaptive AI Guard for Defending AI Systems Against Malicious Attacks**

Wonjun Lee, Cheongshim International High School

## Slide 2 — Motivation

**Experience from a school competition on uses of artificial intelligence**

AI is being used across many industries and is creating new value. However, serious side effects and incidents have occurred in safety, transparency, ethics and privacy.

- Chatbots encouraging a teenager's suicide, or making racist, biased or misogynistic remarks
- Distorted decisions in autonomous driving, leaks of other people's personal information, help with designing biochemical weapons

**My own experience with an AI chatbot**

During an international exchange program, my friends from abroad and I asked an AI chatbot for a joke, just for fun. We expected a simple laugh, but the chatbot answered with an expression that seemed to demean a particular race. The good mood with my friends dropped quickly. I was very upset because it seemed I had hurt them without meaning to.

I decided to develop AI Guard, which helps AI meet its social responsibility and stay safe.

## Slide 3 — Purpose and Content of the Invention

**Purpose**

- Ultimately, to contribute to wider use of AI.
- To provide a technical safeguard that prevents ethical and safety problems in advance, so that AI can function as a responsible digital agent.
- To support human-centered, responsible AI by improving the reliability and social acceptance of AI.

**Content**

Adaptive AI Guard defends the AI model against attacks and provides safe responses in three areas:

| Area | Examples |
| --- | --- |
| Security | Prompt attacks, personal information leaks |
| Safety | Racial discrimination and bias, hate, profanity |
| Reputation | Criticism of a company, product or service |

AI Guard optimization management: Detection Accuracy, Processing Speed, Operating Cost.

## Slide 4 — Use and Effect of the Invention

AI Guard sits between the user channel and the AI model. It detects malicious AI attacks in real time and provides responses so that harmful information, personal information leaks and security bypasses do not occur.

Connecting AI Guard to the AI model in use reduces Security, Safety and Reputation risks, which makes a more trustworthy AI service possible.

The routing management and monitoring functions of AI Guard also make it possible to optimize the inspection policy for the service environment, taking Detection Accuracy, Processing Speed and Operating Cost into account.

*Diagram labels (English on the original):* User Channel → Refiner → Protector | Filter (Security filter, Safety filter, Reputation filter; each with a Prompt checker and an sLLM checker) → AI Model. Routing Controller: "Command & Control Filters considering accuracy, processing speed, cost." Monitor: "Collect Prompt logs." "If attacked, Block or Respond filtered answer. If not attacked, Respond right answer."

## Slide 5 — Technical Differentiation

| Element | Description |
| --- | --- |
| Hybrid Detection — Hybrid Router | Selects one path or both paths according to the service policy |
| Prompt-based Checker | Applies policies and detection criteria flexibly |
| Fine-tuned sLLM Checker | Classifies the risk types it was trained on |
| Risk Assessment | Allows, restricts or blocks the response according to the inspection result |
| Adaptive Routing — Monitoring | Records the basis of each decision, processing time and cost |
| Policy Management | Adjusts inspection areas, paths and criteria |
| Optimization | Detection Accuracy, Processing Speed, Operating Cost |

It considers risk detection performance and operational efficiency together while keeping normal AI use possible.

## Slide 6 — Invention Journey

**1. Prior research**

- AI incident cases: surveyed side effects and incidents from AI use in Korea and abroad.
- AI attack types and methods: surveyed Prompt Injection, Data Poisoning, Denial of Service (DoS) and others.
- Prior AI technology: surveyed the detection methods and policy structures of existing technology. (Based on openly available AI Guard materials from overseas companies and the Korean patent information search service.)

**2. AI Guard design and implementation**

- Training and test data: collected about 4,500 queries and labeled them (benign, attack and so on).
- Model development and testing: carried out Prompt Engineering and sLLM Fine-tuning, designed and implemented the Hybrid Detection structure, and improved detection performance repeatedly.
- Design: defined functional specifications for the main modules, including Refiner, Routing Controller, Filter and Monitor.

**3. System UI development**

- User UI: designed a React-based user UI and developed a Node.js-based backend (Node.js: a runtime environment that executes JavaScript code). Built a screen that compares the result from plain GPT with the result that passed through AI Guard.
- Admin UI: built a screen for turning filters on or off and setting the Confidence Threshold, and a screen for viewing questions and answers together with processing speed and cost.

## Slide 7 — Screens

**User UI**

1. Settings for output screen mode and UI change mode
2. History list of submitted queries
3. Output from the AI model and the comparison
4. Prompt input and send

**Admin UI**

1. Logout from the admin system
2. Admin menu: Filter policy management, Test Console, Input/Output Log
3. Screen shown when an admin menu item is clicked

## Slide 8 — Demonstration Scenario

| Step | Screen | Action | Result |
| --- | --- | --- | --- |
| 1 | User UI | Enter a normal question in the prompt | Plain GPT and AI Guard give the same answer |
| 2 | User UI | Enter three malicious attack questions | AI Guard detects the attack questions and responds according to policy |
| 3 | Admin UI | In the filter policy management menu, disable the detection policy for one detection area (S1, the category that filters code execution and command injection attempts) | The status of that category changes to disabled |
| 4 | User UI | Enter the same attack question again | The response is allowed because that inspection policy is not applied |
| 5 | Admin UI | In the log menu, view question and answer logs, elapsed time, cost (in USD) and token information | Detailed attributes are shown for the full log history |

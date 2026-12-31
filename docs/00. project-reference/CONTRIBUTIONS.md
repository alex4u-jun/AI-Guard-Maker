# Contributions and Collaboration

**AI Guard | Wonjun Lee | Project Portfolio | 2024–2026**

I was responsible for the design of the early AI Guard and the implementation of its prototype. After commercialization, I remained responsible for the design, implementation, and technical improvement of the commercial core engine, `ai-guard-pro`, and the integrated applications were developed with a security company, with the roles divided between us. This document separates the scope of my individual work from the scope of the collaboration.

## 1. Initial Prototype — My Work

I conceived, designed, and implemented the initial prototype, completed in May 2025, myself.

- **System Design:** I designed the five components (Refiner, Protector, Filter, Routing Controller, and Monitor) and the input/output processing flow.
- **Data Preparation:** I collected public data, queries generated with AI, and queries I wrote myself, and classified and labeled them by risk type.
- **Model Development:** I implemented the GPT-4o mini based Prompt Checker and the prompts for risk detection, and ran LoRA fine-tuning experiments on Llama Guard family models and Gemma 3 4B for risk classification. The early trained models are not used in the current core engine.
- **Hybrid Detection Integration:** I connected the Prompt Checker and the fine-tuned small-LLM checker, and implemented a hybrid detection structure that selects the inspection path according to the service policy and passes the decision to the later response handling.
- **Prototype Implementation:** I implemented risk detection, policy application, response control, the user and admin interfaces, and the function for reviewing inspection results.
- **Manual Evaluation:** I entered the test queries, checked the responses, and tallied the decisions myself, then analyzed false positives and false negatives to improve the data and the detection criteria.

The results of this early work are in [Original Architecture](../01.%20early-development/01.%20architecture/ORIGINAL-ARCHITECTURE.md), [Fine-tuning](../01.%20early-development/02.%20fine-tuning/FINE-TUNING.md), and [Prototype Implementation](../01.%20early-development/03.%20implementation/PROTOTYPE-IMPLEMENTATION.md).

## 2. Commercial Core Engine — My Work

I designed and implemented the core engine `ai-guard-pro` to reflect real enterprise security requirements, and I have kept improving it. The core technology I was responsible for and where it is implemented are as follows.

| Engineering Area | My Contribution | Representative Source Code |
| --- | --- | --- |
| Inspection Pipeline | Designed and implemented the inspection order and per-stage control, context reconstruction, and model-based classification | [guardrail_service.py](../../ai-guard-pro/ai-guard-pro/app/services/guardrail_service.py), [guardrail_stages.py](../../ai-guard-pro/ai-guard-pro/app/services/guardrail_stages.py) |
| Semantic Search & Policy | Integrated embedding-based search; applied per-tenant security policy and detection criteria | [vector_service.py](../../ai-guard-pro/ai-guard-pro/app/services/vector_service.py), [guardrail_loader.py](../../ai-guard-pro/ai-guard-pro/app/services/guardrail_loader.py) |
| Decision Handling | Structured the inspection results; ATTACK/BENIGN/ERROR distinction and record handling | [guardrail_result.py](../../ai-guard-pro/ai-guard-pro/app/services/guardrail_result.py), [guardrail_context.py](../../ai-guard-pro/ai-guard-pro/app/services/guardrail_context.py) |
| File Inspection & DLP | Integrated attachment inspection, enterprise confidentiality risk inspection, and PII detection and masking into the engine | [file_scan.py](../../ai-guard-pro/ai-guard-pro/app/routers/file_scan.py), [file_service.py](../../ai-guard-pro/ai-guard-pro/app/services/file_service.py) |
| Engine API & Data Integration | Core engine API, the engine's data processing structure, model server integration, and definition of integration requirements for external applications | [Routers](../../ai-guard-pro/ai-guard-pro/app/routers/), [Database Models](../../ai-guard-pro/ai-guard-pro/app/database/models.py), [Model Providers](../../ai-guard-pro/ai-guard-pro/app/providers/) |

The table above shows the scope of my implementation in the engine, by function. The detailed processing structure is in [ARCHITECTURE.md](../03.%20current-system/ARCHITECTURE.md), and the history of technical changes is in [ENGINE-EVOLUTION.md](../02.%20engine-evolution/ENGINE-EVOLUTION.md).

## 3. Enterprise Collaboration — In the Forest

In October 2025, after an introduction by the patent attorney and technical discussions, I entered a strategic partnership with the security company In the Forest. In the Forest passed on customer requirements and the real operating environment, and based on these I revised and extended the engine's functions and the requirements for integration with external systems.

- **Sa-woong Kim (김사웅), CEO:** Handled discussions on commercialization of the technology, customer requirements, and service operating conditions.
- **Dong-min Seo (서동민), Technical Lead:** Handled technical discussions on integrating the engine with external applications and on implementation requirements.

| Component | My Responsibility | In the Forest's Responsibility |
| --- | --- | --- |
| Initial AI Guard Prototype | Designed and implemented the whole system and the user and admin interfaces | Did not take part in developing the initial prototype |
| `ai-guard-pro` | Designed and implemented the core engine; improved the API and engine functions | Passed on customer requirements and discussed technical integration |
| `ai-guard-admin` | Defined the integration requirements between the core engine API and the admin functions | Implemented the backend, UI/UX, and database of the AI Guard admin system |
| `llm_qa_system` | Defined the integration requirements between the core engine API and the user service | Implemented the backend, UI/UX, and database of the AI question-answering platform |
| `llm_qa_admin_system` | Defined the integration requirements between the core engine API and the platform management functions | Implemented the backend, UI/UX, and database of the platform admin system |

The core engine's database schema and its policy and inspection data processing functions are within my implementation scope. The backend, UI/UX, and database of the three integrated applications were handled by In the Forest.

The commercial source code I am submitting is limited to the core engine I developed, [ai-guard-pro](../../ai-guard-pro/ai-guard-pro/). The commercial user and admin applications used in the [Working Demo](../../ai%20guard%20demo.mp4) are integrated applications implemented by the partner company, and the demo uses them to show the engine I developed in operation.

## 4. Mentors and External Feedback

| Contributor | Role |
| --- | --- |
| **Gu-seong Kwon (권구성), Patent Attorney** | Supported the review and filing of the patent specification and drawings, and introduced In the Forest after reviewing the invention's potential for industrial use. |
| **Woong-won Kwon (권웅원), CISO of Samsung Life Insurance** | In March 2025, replied to a request for technical review that I had emailed directly to several security experts. Gave views on what set the initial design apart, the balance of accuracy, speed, and cost, and its potential for use in industry settings. |

The roles of these two experts were patent support, technical advice, and the introduction to a partner. They were not responsible for any direct implementation of the initial prototype or the core engine.

## 5. AI-assisted Development and Attribution

- **Claude (Anthropic):** I used it during development of the final engine for error analysis and debugging of existing code, refactoring, and performance optimization. I reviewed and revised the suggested or generated code changes myself before applying them. I decided the core architecture, the technical decisions, and the integration requirements.
- **ChatGPT (OpenAI):** I used it to generate some of the training queries when building the initial data. Selecting, classifying, and labeling them was my work. I also used it to polish the wording of the portfolio documents and to generate, from my source code, drafts of the flowcharts (SVG) and graph images in these documents, which I then reviewed and revised myself.
The base models and external libraries themselves are not my creations. I designed and implemented the inspection structure and service logic that combine them.

The specific sources and scope of use of external models, datasets, libraries, and development tools are listed in [SOURCES.md](SOURCES.md).

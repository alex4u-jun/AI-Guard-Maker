# AI Guard

**AI Guard | Wonjun Lee | Project Portfolio | 2024–2026**

I developed AI Guard to respond to security threats, harmful responses, and sensitive-information leaks in AI services. My goal is to reduce potential risk while keeping normal AI use intact.

This repository provides a source code snapshot of the current commercial core engine, `ai-guard-pro`, prepared for admissions review, together with early development materials. The initial prototype is presented mainly through design documents, model training code and data samples, implementation screens, and an evaluation summary.

## 1. Project Overview

In 2024, at a Round Square international exchange program, I asked an AI chatbot for a joke with friends from other countries and received a response that seemed to demean a race. Through this experience I saw the problem that a wrong answer from an AI can affect real people and relationships.

To solve this problem, starting in 2024 I conceived a bidirectional guardrail structure that inspects both input and output. I implemented the initial prototype with prompt engineering based on GPT-4o mini, and separately experimented with a risk classification model through LoRA fine-tuning. I completed the initial prototype in May 2025. After that, I reflected the requirements of real enterprise environments and developed it into the current core engine, which takes isolated network operation, detection accuracy, processing speed, and cost into account.

The full course of the project, from the initial idea through invention, patent, external expert feedback, and commercialization, is documented in [DEVELOPMENT-LOG.md](docs/00.%20project-reference/DEVELOPMENT-LOG.md).

## 2. Recommended Review Path

After reading the project overview, **I recommend watching the Working Demo first.** Once you have seen the system in operation, you can choose the technical and development-process materials that interest you.

![Recommended Review Path](images/review-path.svg)

1. **[Working Demo](#working-demo)** — A demo video that shows the actual engine in operation and its inspection results.
2. **Current System** — [ARCHITECTURE.md](docs/03.%20current-system/ARCHITECTURE.md) describes the technical structure of the final engine, [ai-guard-pro](ai-guard-pro/ai-guard-pro/) contains the core implementation code, and [EVALUATION.md](docs/03.%20current-system/EVALUATION.md) describes the performance evaluation.
3. **Engineering Process** — Shows the early design and implementation, and how the core engine was technically improved.
    - **Early Development:** [Original Architecture](docs/01.%20early-development/01.%20architecture/ORIGINAL-ARCHITECTURE.md), [Fine-tuning](docs/01.%20early-development/02.%20fine-tuning/FINE-TUNING.md) and [Dataset Description](docs/01.%20early-development/04.%20datasets/dataset-description.md), [Prototype Implementation](docs/01.%20early-development/03.%20implementation/PROTOTYPE-IMPLEMENTATION.md)
    - **Engine Evolution:** [ENGINE-EVOLUTION.md](docs/02.%20engine-evolution/ENGINE-EVOLUTION.md) — Describes the technical problems I faced, the alternatives I considered, the main design decisions, and the trade-offs in moving from the initial prototype to the final commercial engine. The main design change cases and regression test results are in [Engineering Change Records (PDF)](docs/02.%20engine-evolution/engineering-change-records.pdf).
4. **Supporting Evidence** — [Patent, expert feedback, invention competitions, and commercialization evidence](docs/04.%20supporting-evidence/)

## 3. Key Features & Technical Differentiators

The core design of AI Guard combines different detection techniques according to the nature of each risk, and reflects each company's policies and the constraints of the real operating environment to balance detection performance, processing speed, and cost. I redesigned the five-stage pipeline of the early commercial engine into three stages and combined context analysis with data protection functions, aiming to detect risk while keeping normal AI use intact.

- **Adaptive Multi-stage Inspection:** Rule-based filtering detects clear policy violations, and semantic similarity search finds queries whose meaning is similar to existing risk patterns. Queries not blocked in the earlier stages are analyzed further by LLM classification. This extends detection coverage and reduces unnecessary follow-up risk inspection.
- **Context-aware Detection:** Before the final AI classification, the engine uses the current query and the conversation context to reconstruct the meaning of requests that are ambiguous or indirectly worded. This is used to analyze risks that are hard to judge from a single sentence alone.
- **Organization-specific Policy:** The engine applies per-tenant rules, detection criteria for each risk category, and response policies. Inspection results and operating records can be used for false positive and false negative analysis and for policy improvement.
- **Enterprise Data Protection:** The engine inspects queries and attached files for enterprise confidentiality risk according to the per-tenant policy. It supports PII detection and masking, and input masking based on configured rules, to reduce exposure of sensitive information and help normal document use.
- **Reliable Decision Handling:** The engine distinguishes ATTACK, BENIGN, and ERROR, and handles confirmed policy violations, benign decisions, and recognized inspection failures separately.
- **On-premises Deployment:** The engine uses internal embedding and LLM servers to lower dependence on external AI APIs and support operation in an isolated network.

The detailed design of the stage-by-stage processing flow, model configuration, database, and API is described in [ARCHITECTURE.md](docs/03.%20current-system/ARCHITECTURE.md). The process of comparing technical alternatives and improving the inspection structure is described in [ENGINE-EVOLUTION.md](docs/02.%20engine-evolution/ENGINE-EVOLUTION.md).

## 4. Core Source Code

The current core engine, which I designed and implemented, is in [ai-guard-pro](ai-guard-pro/ai-guard-pro/). The following files are the main entry points for reviewing the source code.

| Source Code | Responsibility |
| --- | --- |
| [guardrail_service.py](ai-guard-pro/ai-guard-pro/app/services/guardrail_service.py) | Overall inspection control |
| [guardrail_stages.py](ai-guard-pro/ai-guard-pro/app/services/guardrail_stages.py) | Stage-by-stage inspection and Query Rewrite |
| [guardrail_result.py](ai-guard-pro/ai-guard-pro/app/services/guardrail_result.py) | Decision handling |
| [file_scan.py](ai-guard-pro/ai-guard-pro/app/routers/file_scan.py) | Attached-file and output DLP inspection API |

The detailed implementation files for each function are linked from the corresponding technical descriptions in the architecture document.

## 5. My Contributions

- **Initial Prototype:** I was directly responsible for the idea, system design, data construction, model experiments, implementation of the user and admin interfaces, and my own evaluation.
- **Commercial Core Engine:** I was responsible for the design and implementation of the core engine, `ai-guard-pro`, and for the integration API. In the Forest, a security company with which I formed a strategic partnership, relayed the customers' requirements and implemented the commercial user and admin applications and the database for those applications. The commercial service screens in the demo are part of the result of this collaboration.

While developing the final engine, I used Claude for debugging, refactoring, and performance optimization, and I reviewed and revised the changes myself. The detailed contributions of myself and my collaborators are documented in [CONTRIBUTIONS.md](docs/00.%20project-reference/CONTRIBUTIONS.md), and the sources of external technologies and development tools are documented in [SOURCES.md](docs/00.%20project-reference/SOURCES.md).

## 6. Runtime Environment

The core engine is a FastAPI-based service. A complete run requires PostgreSQL/pgvector, adequate GPU resources, a model-serving endpoint, and policy data for review.

- [main.py](ai-guard-pro/ai-guard-pro/main.py)
- [requirements.txt](ai-guard-pro/ai-guard-pro/requirements.txt)
- [Dockerfile](ai-guard-pro/ai-guard-pro/Dockerfile)
- [init.sql](ai-guard-pro/ai-guard-pro/init.sql)

### Working Demo

Without installing the full service, you can see how AI Guard actually operates and what its inspection results look like in the demo video.

**[Watch AI Guard Demo](https://alex4u-jun.github.io/AI-Guard-Maker/demo.html)**

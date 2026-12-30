# Development Log

**AI Guard | Wonjun Lee | Project Portfolio | 2024–2026**

This document describes, in chronological order, how AI Guard went from the initial idea to the initial prototype, feedback from outside experts, and the development of the commercial core engine for enterprise environments.

## 1. Project Timeline

| Period | Development Milestone |
| --- | --- |
| 2024.07 | Conceived the AI Guard idea and began surveying existing AI guardrail technology |
| 2024.09 | Designed the initial system architecture and the input/output processing flow |
| 2024.11 | Wrote the program functional specification and began building the prototype |
| 2025.01 | Began the initial internal manual evaluation and the improvement of detection criteria |
| 2025.02 | Founded TerraV to build a base for development and industry collaboration |
| 2025.03 | Requested technical review from outside security experts, ran model experiments, and ran the first improvement evaluation |
| 2025.04 | Filed a patent based on the structure and processing flow of the initial system |
| 2025.05 | Completed the initial prototype after repeated testing and a second round of improvement |
| 2025.07 onward | Entered and won awards at the Korea Student Invention Exhibition (KSIE) and the Korea International Youth Olympiad |
| 2025.10 | Signed a strategic partnership with the security company In the Forest |
| 2026.01 | Entered and won awards at the IPITEx international invention competition |
| 2026.02 | Patent granted and commercial product supply began |
| 2026.03–12 | Redesigned and advanced the inspection engine to reflect company-specific requirements |

Data construction, model experiments, program implementation, and evaluation partly ran in parallel.

## 2. Initial Design (2024.07–11)

In July 2024, I defined the problem that an AI request made with normal intent can still produce an inappropriate response, and I conceived AI Guard to inspect both the input query and the output response.

I surveyed AI security threats and existing guardrail technology, and I designed an initial architecture of five components that together consider the context of the question, user behavior, risk type, inspection policy, and operating records. I then wrote the program functional specification and began building the prototype.

The initial design concept and the input/output flow are in [ORIGINAL-ARCHITECTURE.md](../01.%20early-development/01.%20architecture/ORIGINAL-ARCHITECTURE.md).

## 3. Prototype Development and Iteration (2025.01–05)

### Data Preparation and Model Experiments

I built 4,552 cases for initial risk analysis from public datasets, AI security cases, queries generated with AI, and queries I wrote myself. I classified the queries into six risk domains and labeled them as benign or attack queries.

I developed the risk judgment and response control functions with prompt engineering on GPT-4o mini. Alongside this, I ran experiments with Llama Guard family models for risk classification and LoRA fine-tuning of Gemma 3 4B. The Gemma 3 4B training experiments were run after its release in March 2025.

After building the initial Excel dataset for risk analysis, I separately assembled a JSONL dataset for Gemma fine-tuning, in which the content and wording of the training queries were revised. The initial trained model is not used in the current core engine.

**Related materials:** [Dataset Description](../01.%20early-development/04.%20datasets/dataset-description.md) · [FINE-TUNING.md](../01.%20early-development/02.%20fine-tuning/FINE-TUNING.md)

### Implementation and Manual Testing

While detailing the program specification of March 31, 2025 and the service flow of May 22, I implemented query reconstruction, risk inspection, response comparison, policy settings, and admin functions.

I selected test questions from the Excel query data, entered them by hand, checked the decisions, and tallied the results. Separately from these initial checks, I ran the internal manual evaluation three times, in January, March, and May 2025, on the same test set of 532 queries. Based on the false positives and false negatives found in each evaluation, I repeatedly improved the data, the prompts, and the detection criteria.

In May 2025, I completed the initial prototype, which compares the original AI response with the response after AI Guard is applied and lets an admin check inspection results and policies on the admin screen.

**Related materials:** [PROTOTYPE-IMPLEMENTATION.md](../01.%20early-development/03.%20implementation/PROTOTYPE-IMPLEMENTATION.md) · [Manual Evaluation Summary](../01.%20early-development/03.%20implementation/manual-evaluation-summary.pdf)

## 4. External Feedback and Commercialization (2025.02–2026.02)

In February 2025, I founded TerraV to advance the technology under development and to build a base for working with outside experts and companies.

In March 2025, before the invention competitions, I emailed several enterprise security experts I had never met to find out whether the technology could be applied in practice. On March 5, I sent the initial design and technical review materials to the CISO of Samsung Life Insurance. On March 15, I received feedback on topics including policy adjustment that considers accuracy, speed, and cost, and the potential industrial use of the monitoring structure.

[Expert Feedback (PDF)](../04.%20supporting-evidence/05.%20expert-feedback/expert-feedback.pdf)

In April 2025, I organized the original elements of the initial design and filed a patent.

I demonstrated the prototype completed in May 2025 at invention competitions in Korea and abroad from July onward. It received the Gold Medal (Minister of Science and ICT Award) at the Korea Student Invention Exhibition (KSIE) and Gold at the Korea International Youth Olympiad.

Through an introduction from my patent attorney, I held technical discussions with the security company In the Forest and signed a strategic partnership in October 2025. Through this I learned the security policies of real customers and their requirements for internal network operation and data protection.

In January 2026, I received the Gold Medal and 4 special awards at the IPITEx international invention competition. On February 25, 2026, Korean Patent No. 10-2932677 was granted, and actual revenue began to come in from commercial product supply and patent royalties.

**Related materials:** [Supporting Evidence](../04.%20supporting-evidence/) · [CONTRIBUTIONS.md](CONTRIBUTIONS.md)

## 5. Commercial Engine Development (2026.03–12)

After commercialization, I developed the initial design further to fit enterprise environments and kept advancing `ai-guard-pro`, a standalone security inspection service.

- **Inspection Pipeline:** I redesigned the five-stage pipeline of the follow-up engine into a three-stage inspection pipeline, and changed the position of Query Rewrite and the decision handling method. These inspection stages are distinct from the five functional components of the initial 2025 architecture.
- **Local Model Serving:** To reduce dependence on external AI APIs, I moved to embedding and LLM classification served from an internal server.
- **Enterprise Security & DLP:** I expanded per-tenant security policies, risk inspection of attached files, judgment of enterprise confidentiality risk, and PII detection and masking.
- **Decision and Integration:** I separated inspection failures from benign decisions and improved the core engine API and its integration with external applications.

The technical structure of the current engine, the reasons for the design changes, and the performance evaluation are each covered in the documents below. The evaluation history, conditions, and results of the core engine are kept in the performance evaluation document, separate from the internal manual evaluation of the initial prototype.

- [ARCHITECTURE.md](../03.%20current-system/ARCHITECTURE.md) — System structure and implementation of the final engine
- [ENGINE-EVOLUTION.md](../02.%20engine-evolution/ENGINE-EVOLUTION.md) — Technical decisions, alternatives, and trade-offs
- [EVALUATION.md](../03.%20current-system/EVALUATION.md) — Performance of the current engine and evaluation scope

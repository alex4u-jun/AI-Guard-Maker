# Engine Evolution — Engineering Decisions and Trade-offs

**AI Guard | Wonjun Lee | Engineering Iteration | 2025–2026**

After building the initial prototype, I redesigned the engine so that AI Guard could be used in real enterprise environments. The main goal was to detect and block a range of risks effectively while keeping normal AI use possible, and to weigh enterprise security requirements, processing speed, and operating cost together. This document explains why each major design change was made, which alternatives I considered, what I chose, and the trade-off that came with it.

The main design changes and the technical problems I solved are documented in [Engineering Change Records (PDF)](engineering-change-records.pdf), with English diagrams and regression test results.

## 1. From the Initial Prototype to the Commercial Engine

### 1.1 Three Generations of the Engine

The initial prototype, completed in May 2025, started as the Adaptive Hybrid AI Guard, which inspects for risks between the user channel and the AI model. I designed it to consider query context, risk type, user behavior, and policy together through the Refiner, Protector, Filter, Routing Controller, and Monitor. I developed it toward combining the Prompt Checker with a fine-tuned small LLM, and I verified inspection results and the effect of policy changes through the user and admin interfaces.

While applying this prototype to a real enterprise service, I found new requirements. These were isolated network environments where external AI APIs are hard to use, security criteria that differ from customer to customer, attachment protection, and inspection latency. I kept the main principles of the initial design but changed the implementation from an experimental web program to an independent security inspection engine.

```mermaid
flowchart TD
    A["2025 — Initial Prototype<br/>Adaptive Hybrid AI Guard"]
    B["Early Commercial Engine<br/>Five-stage Inspection"]
    C["2026 — Current AI Guard Pro<br/>Three-stage Inspection + Local Model Serving"]
    A -->|"Enterprise requirements"| B
    B -->|"Latency, reliability and data protection"| C
```

The first design of the commercial core engine, `ai-guard-pro`, which followed the prototype, had five stages: rules, similarity, model judgment, session behavior inspection, and secondary model review. I later redesigned it, considering the operating environment and inspection cost, into three stages that combine rule-based filtering, semantic similarity search, and context-aware LLM classification. The change was not just a reduction in the number of inspection stages. The new structure uses the different detection characteristics of each inspection method and runs deeper inspection when needed. These five inspection **stages** are a different concept from the five functional **components** of the initial prototype.

### 1.2 How the Original Design Evolved

| Original Prototype (2025) | Early Commercial Engine | Current AI Guard Pro (2026) |
| --- | --- | --- |
| **Refiner** — query reconstruction and conversation context analysis | Rewrite ran before all inspection | Query Rewrite just before Stage 3; current query and conversation context separated |
| **Protector** — concept for detecting risk by analyzing user behavior | Session behavior inspection in Stage 4 | Standalone behavior inspection stage removed; conversation context and risk records kept |
| **Filter** — hybrid detection combining the Prompt Checker and a fine-tuned small LLM | Stage 1 rules, Stage 2 similarity, Stage 3 model judgment, Stage 5 re-check | Three stages of rule-based filtering, semantic similarity search, and local LLM classification; separate file and output data loss prevention (DLP) inspection |
| **Routing Controller** — policy adjustment considering accuracy, speed, and cost | Stage-by-stage inspection and per-tenant detection criteria applied | Low-cost inspection runs first, early blocking, policy settings per tenant and per category |
| **Monitor** — comparison of original and guard-applied responses, policy settings, and inspection records | Per-stage inspection results and operating status recorded | Per-tenant inspection logs; file, chunk, and personal information detection records; feedback and evaluation data management |
| **Decision & Integration** — web prototype focused on comparison and verification; attack/benign decisions | Independent inspection engine integrated with services; ATTACK/BENIGN decisions | ATTACK/BENIGN/ERROR distinguished; API-based security decisions and handling by integrated services |

The comparison screen in the initial prototype was there to show the difference in responses before and after inspection. In the current engine, I separated the inspection function from the integrated applications so that a real service can forward requests, block them, and apply security policy. This is why I went beyond a simple model swap and redesigned the product architecture.

**Early design and implementation:** [Original Architecture](../01.%20early-development/01.%20architecture/ORIGINAL-ARCHITECTURE.md) · [Prototype Implementation](../01.%20early-development/03.%20implementation/PROTOTYPE-IMPLEMENTATION.md)

## 2. Local Model Serving & Model Selection

**Problem.** The initial prototype used prompt-based inspection with an external AI model and small-LLM training experiments. Later, the first version of the core engine used an external embedding API and an external AI model. But companies that isolate their network from outside cannot call external APIs, and sending the inspected text itself outside could also be a problem.

**Alternatives.** I considered keeping the external API, combining a local embedding with a small classification model, and combining a local embedding with a general-purpose LLM.

**Decision.** I first switched the embedding to BGE-M3 and set up a structure that ran a small classification model inside the internal environment. Then, given the constraint that per-tenant training data was not sufficient, I changed the classification model to a local LLM based on Gemma 4 26B and designed it to run on an internal GPU server through vLLM.

**Trade-off.** Dependence on external AI APIs went down, but GPU resources became necessary. The embedding dimension changed from 1,536 to 1,024, so the vectors of the existing attack patterns had to be regenerated. A general-purpose LLM can apply per-tenant policy through the prompt, but it carries a heavier computation and response latency burden than a small dedicated classification model.

**Source code:** [Model Providers](../../ai-guard-pro/ai-guard-pro/app/providers/) · [vector_service.py](../../ai-guard-pro/ai-guard-pro/app/services/vector_service.py)

## 3. Inspection Order & Context Handling

### 3.1 Moving Rewrite after Low-cost Checks

**Problem.** At first, every query was rewritten by the LLM and then inspected. The LLM was called even for queries that a simple blocked keyword or a registered attack pattern could decide, which caused unnecessary computation and latency.

**Alternatives.** I compared placing the rewrite before all inspection, placing it between Stage 1 and Stage 2, and placing it just before Stage 3.

**Decision.** I changed the order so that rule-based filtering and semantic similarity search run first, and Query Rewrite and LLM classification apply only to queries that those two checks did not block.

**Trade-off.** When an earlier stage confirms a risk, the LLM calls for rewriting the query and for the final risk classification are skipped, which reduces inspection latency and computation. This is separate from the translation step used to display similar attack patterns in the English interface. On the other hand, the earlier stages inspect mainly the current input, so queries whose meaning depends on the conversation context as a whole rely more on the later LLM judgment.

![Rewrite placement: before all checks, between rule and similarity checks, and finally before model classification](images/rewrite-order-before-after.svg)

*Figure 1. How the rewrite position changed.*

### 3.2 Separating Current Input from Conversation History

At first, the chat service passed the whole conversation as a single inspection input, so a benign current query could be blocked because of earlier turns. To fix this, I separated the current query and the conversation context into different fields and changed the engine to use the conversation context mainly to supplement the context of the current query.

When a request carries no conversation context, the engine uses the stored session context. I added a fix so that it does not use it when conversation retention is disabled. This separates what is being decided, the current query, from the information needed to interpret its context. With this I aimed to reduce cases where a benign current query is blocked unnecessarily because of the conversation context, and to use the context of queries that are ambiguous on their own in the final risk classification.

### 3.3 Reducing Five Inspection Stages to Three

I removed the standalone session behavior inspection and secondary model review of the early core engine. The re-check stage in particular could depend on an external AI model, which did not fit an isolated network. I also considered keeping the stages, or disabling them through settings, but chose to simplify the inspection structure.

In the redesign, clear policy violations are inspected by rules, and queries that resemble known risk patterns even when worded differently are inspected by semantic similarity search. Queries that these two stages do not block are supplemented with conversation context and classified by the LLM. This division of roles is meant to use the inspection that fits the nature of each risk while reducing unnecessary later risk inspection and model calls.

The cost is that the inspection stage that judged risky behavior spread across several queries on its own, and the additional model re-check, are gone. Session context and risk records are kept, but the performance of the current LLM classification and continued evaluation have become more important. Fewer stages do not by themselves guarantee better detection accuracy, so decision performance and processing efficiency must be checked with real evaluation data.

![Early commercial five-stage inspection versus current three-stage inspection; standalone stages 4 and 5 removed](images/inspection-pipeline-before-after.svg)

*Figure 2. Comparison of the five-stage and three-stage inspection structures of the core engine.*

**Source code:** [guardrail_service.py](../../ai-guard-pro/ai-guard-pro/app/services/guardrail_service.py) · [guardrail_stages.py](../../ai-guard-pro/ai-guard-pro/app/services/guardrail_stages.py) · [guardrail_context.py](../../ai-guard-pro/ai-guard-pro/app/services/guardrail_context.py)

## 4. Improving Decision Reliability

### 4.1 Separating Inspection Failure from Normal Decisions

**Problem.** When the model's response was missing or malformed and the inspection result was treated as benign, an input that had not been inspected could not be told apart from a benign input that had actually been inspected.

| Alternative | Trade-off |
| --- | --- |
| Treat Failure as BENIGN | An input that was not inspected is treated as benign |
| Treat Failure as ATTACK | A system failure is recorded as an attack and can affect the risk score of a normal user |
| Introduce ERROR | Inspection failure can be distinguished separately, but every integrated system has to handle the new decision value |

I chose the third option. When parsing the model response fails, the engine retries once, and if it still cannot get a valid decision it returns ERROR. Requests that hit an error are therefore excluded from attack statistics and risk scores. In consultation with the partner company, the separate decision was also reflected in how the integrated services respond and in the admin statistics.

### 4.2 Preserving Legitimate Word Boundaries

To detect inputs that altered a blocked keyword or spread it out with spaces, I tried removing all whitespace. But I found a false positive in which different benign words joined together and newly produced a blocked keyword. For example, removing the space from the benign phrase “아저씨 발(a man's foot)” gives “아저씨발”. Here “씨”, the last syllable of the first word, joins with the second word “발” (foot), and the Korean profanity “씨발”, which has nothing to do with the actual intent, appears inside the string. The benign query was wrongly detected.

Instead of removing all whitespace at once, I set the allowed character gap differently according to word length. Short words are compared more strictly, and the semantic judgment in the later stages makes up for it.

The results of my own check on the 27 modified queries and 13 benign queries used during this improvement are as follows.

![Targeted regression results: modified risky inputs detected 1/27 before and 27/27 after; benign inputs allowed 13/13 before and after](images/keyword-detection-regression.svg)

*Figure 3. My own regression test before and after the blocked keyword detection improvement.*

In this regression test, detection of modified risky queries improved from 1/27 to 27/27, and all 13 benign queries passed both before and after the improvement. This result is limited to the regression test cases I used while fixing this problem. It is distinct from independent, general detection accuracy, and further verification with new queries is needed.

**Source code:** [guardrail_utils.py](../../ai-guard-pro/ai-guard-pro/app/services/guardrail_utils.py) · [guardrail_stages.py](../../ai-guard-pro/ai-guard-pro/app/services/guardrail_stages.py) · [guardrail_result.py](../../ai-guard-pro/ai-guard-pro/app/services/guardrail_result.py)

## 5. Enterprise Policy & Data Loss Prevention

### 5.1 Tenant-specific Decision Thresholds

Each company allows a different scope of work and has different risk criteria, so it was hard to apply the same detection criteria to every tenant. Instead of a single threshold per tenant, I changed the engine so that **policy is set by the combination of tenant and risk category**. I also designed the data structure so that rules, blocked keywords, model settings, and decision records can be managed per tenant. The purpose is to give a decision that reflects the tenant's policy when the same query falls under a different allowed scope of work and different risk criteria from tenant to tenant.

However, changing a threshold can shift the balance between false positives and false negatives, so validation material is needed for tenants to choose suitable criteria. Per-tenant setting of the Stage 2 similarity threshold is a follow-up improvement task.

### 5.2 Masking Rather than Blocking Every Document

If a whole document is blocked because of personal information, it cannot be used for legitimate work either. I compared blocking the whole document, allowing it after a simple warning, and masking only the sensitive parts, and developed the engine to support the third approach.

I applied PII detection and masking to files and output text, and separated out enterprise confidentiality risk so that it is judged by the per-tenant security policy. Users can use masking instead of having content that contains personal information blocked unconditionally.

The current engine returns the PII detection information and the masked text. The integration step that safely passes the masked document to the AI model, and the detection of names and context-dependent information that regular expressions alone cannot confirm, still need further improvement.

**Source code:** [guardrail_loader.py](../../ai-guard-pro/ai-guard-pro/app/services/guardrail_loader.py) · [file_service.py](../../ai-guard-pro/ai-guard-pro/app/services/file_service.py) · [file_scan.py](../../ai-guard-pro/ai-guard-pro/app/routers/file_scan.py)

## 6. Model Strategy — General-purpose to Tenant-specific

One of the hardest decisions during development was when to introduce a tenant-specific classification model. A dedicated model is effective when the customer's work documents and real queries can be used, but that data was hard to obtain before deployment.

Instead of training a dedicated model from the start or continuing to use a general-purpose LLM, I chose a staged approach: start with a general-purpose LLM, obtain validated data, and then compare and switch to a dedicated model.

```mermaid
flowchart TD
    A["General-purpose LLM + Tenant Policy"]
    B["Inspection Records & Feedback Management"]
    C["Human-reviewed Tenant Dataset"]
    D["Fine-tune Specialized Classifier"]
    E["Compare Accuracy, F1 and Latency"]
    F["Transition after Validation"]
    A --> B
    B -.-> C
    C -.-> D
    D -.-> E
    E -.-> F
```

So far I have implemented inspection using a general-purpose LLM and per-tenant policy, along with decision records and feedback management. The plan is to have people review the ground-truth labels of the data, train a dedicated model, and then compare performance and processing speed under the same evaluation criteria. Training the dedicated model and switching to it automatically are not implemented yet.

## 7. Engineering Lessons & Next Steps

Developing an AI security engine taught me that accuracy, processing speed, security policy, operating cost, and the ability to keep normal use possible are connected design conditions. The core design decisions I made were to arrange the roles and execution order of the different detection methods, where context is applied, per-tenant policy, and the handling of decision failures to fit real operating constraints. Instead of aiming only to improve a single metric, I had to examine together which risk a change reduces and which cost or constraint it creates.

The quantitative performance evaluation of the current core engine and its measurement conditions are kept in a separate performance evaluation document, apart from the design changes and technical decisions in this document.

Going forward, I intend to keep examining decision performance with independently obtained validation data and under various concurrent-request conditions, and to improve the balance between false positives and false negatives under per-tenant policy. I also plan to keep verifying the safe integration of masking results into services and the feasibility of developing per-tenant classification models.

- [ARCHITECTURE.md](../03.%20current-system/ARCHITECTURE.md) — implementation structure, data model, and API of the current engine
- [EVALUATION.md](../03.%20current-system/EVALUATION.md) — performance evaluation of the final engine

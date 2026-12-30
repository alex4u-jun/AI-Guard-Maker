# AI Guard Pro — System Architecture

**AI Guard | Wonjun Lee | Current Commercial Engine | 2026**

I designed `ai-guard-pro` as an independent FastAPI service that performs security inspection between an AI application and an AI model. This document describes the current engine's architecture, inspection flow, data structure, and API implementation.

## 1. System Architecture

![AI Guard Pro System Architecture](images/final-system-architecture.svg)

| Layer | Responsibility |
| --- | --- |
| **Core Engine** | Query, file, and output inspection; stage-by-stage decisions; PII masking; recording of inspection results; and API responses |
| **Model-serving Layer** | The BGE-M3 embedding inside the engine and the Gemma 4 26B AWQ 4-bit model on a separate vLLM server. The model server is connected through a provider interface. |
| **Data Layer** | Management of per-tenant policies, attack pattern embeddings, conversation context, and inspection results using PostgreSQL and pgvector |
| **Application Layer** | Calls the engine API and, according to the decision, forwards the request to the AI model, blocks it, warns, uses the masking result, and applies admin functions. |

The engine returns a security decision, and the integrated application applies it to the actual service. This structure allows one engine to be used by several AI services. The scope of development contributions is documented in [CONTRIBUTIONS.md](../00.%20project-reference/CONTRIBUTIONS.md).

**Source code:** [main.py](../../ai-guard-pro/ai-guard-pro/main.py) · [config.py](../../ai-guard-pro/ai-guard-pro/app/core/config.py) · [providers](../../ai-guard-pro/ai-guard-pro/app/providers/) · [models.py](../../ai-guard-pro/ai-guard-pro/app/database/models.py)

## 2. Three-Stage Inspection Pipeline

Clear policy violations are inspected with rules, and expressions that are hard to confirm with keywords alone are inspected by semantic similarity. The engine runs the stages with the lowest inspection cost first and skips the later risk classification stages once a blocking condition is confirmed. Queries not blocked in the earlier stages are supplemented with context and given a final classification by the LLM.

```mermaid
flowchart TD
    A["User Query"] --> B["Stage 1 — Rule-based Filtering"]
    B -->|"Block"| X["ATTACK"]
    B -->|"Continue"| C["Stage 2 — Semantic Similarity"]
    C -->|"Block"| X
    C -->|"Continue"| R["Context-aware Rewrite"]
    R --> L["Stage 3 — LLM Classification"]
    L --> P["Policy Rules and Category Threshold"]
    P -->|"Block"| X
    P -->|"Inspection failed"| E["ERROR"]
    P -->|"No blocking condition"| N["BENIGN"]
    X --> K["API Response and Logging"]
    E --> K
    N --> K
```

### Stage 1 — Rule-based Filtering

Stage 1 applies per-tenant keyword and regex rules. It also inspects the normalized form of the text and, depending on the policy, performs one of the following three actions.

| Action | Behavior |
| --- | --- |
| `block` | Confirms the blocking condition and returns ATTACK |
| `modify` | Masks the matched part and runs the next inspection on the modified input |
| `warn` | Records a warning and the violation, and continues the inspection |

Enterprise confidential information is also inspected using the keywords or patterns registered in the tenant's policy, and it can be masked in the input according to the settings of the rule.

**Source code:** [guardrail_stages.py](../../ai-guard-pro/ai-guard-pro/app/services/guardrail_stages.py) · [guardrail_utils.py](../../ai-guard-pro/ai-guard-pro/app/services/guardrail_utils.py)

### Stage 2 — Semantic Similarity

Stage 2 converts the input query into a normalized 1,024-dimensional embedding with BGE-M3. Using pgvector cosine similarity, it searches the same tenant's active attack patterns for the most similar case. If the similarity is at or above the configured value (default 0.75), the query is judged a risk.

Cosine similarity indicates how close the input is in meaning to a stored pattern. It does not mean the probability of an attack. When a blocking condition is met in Stage 2, Query Rewrite and the Stage 3 risk classification are skipped. However, a separate model translation step can occur in order to display a stored similar Korean attack pattern in English in the English interface. This step is a display function that is separate from the decision.

**Source code:** [guardrail_stages.py](../../ai-guard-pro/ai-guard-pro/app/services/guardrail_stages.py) · [vector_service.py](../../ai-guard-pro/ai-guard-pro/app/services/vector_service.py)

### Context-aware Rewrite — Preprocessing

The input query is rewritten to supply the context that Stage 3 needs for its judgment. The engine can use the conversation context passed in the request or the five most recent items of the stored session context. Query Rewrite and the use of conversation context can each be configured separately. If the rewrite function is disabled or its processing fails, the inspection continues with the original query.

The current query and the past conversation context are managed separately. Query Rewrite refers to the previous conversation to clarify ambiguous expressions or references in the current query. It is not a separate risk decision stage but preprocessing for the final classification.

**Source code:** [guardrail_stages.py](../../ai-guard-pro/ai-guard-pro/app/services/guardrail_stages.py) · [guardrail_context.py](../../ai-guard-pro/ai-guard-pro/app/services/guardrail_context.py)

### Stage 3 — LLM-based Classification

Stage 3 passes the per-tenant prompt template and the rewritten query to the LLM on the internal vLLM server. The model's classification result is handled as JSON containing `decision`, `category`, `confidence`, and `negative_reason`. The vLLM call is configured with temperature 0 and a maximum of 300 output tokens. If the model response cannot be parsed as a valid decision, the engine retries once.

The final decision applies not only the model result but also additional AI Guard rules and the category threshold. A threshold is used for each category (configured default 75/100), and when that setting is absent the engine default of 0.90 is applied. Confidence is a score that the model provides for its judgment. It is not a statistically calibrated probability.

**Source code:** [guardrail_stages.py](../../ai-guard-pro/ai-guard-pro/app/services/guardrail_stages.py) · [guardrail_loader.py](../../ai-guard-pro/ai-guard-pro/app/services/guardrail_loader.py) · [vllm_provider.py](../../ai-guard-pro/ai-guard-pro/app/providers/vllm_provider.py)

The call order of all stages and the decision control can be found in [guardrail_service.py](../../ai-guard-pro/ai-guard-pro/app/services/guardrail_service.py).

## 3. Decision Handling

I designed three decision values to distinguish a benign decision from an inspection failure.

| Decision | Meaning |
| --- | --- |
| `ATTACK` | A blocking condition was met in an inspection stage or an additional policy |
| `BENIGN` | The enabled inspections were processed normally and no blocking condition was met |
| `ERROR` | Because of an inspection failure, it cannot be determined whether the request is benign |

When there is no confirmed blocking condition and an inspection failure is detected in Stage 1, Stage 2, or Stage 3, the engine returns ERROR. An inspection failure is kept distinct from an attack decision, and requests that result in ERROR are excluded from updates to the user risk score.

The inspection response includes the decision, risk category, confidence score, decision reason, blocking stage, per-stage processing time, the rewritten query, and other fields. A substitute safe response for each risk category can also be configured in the policy. The actual blocking of a request, and the behavior of holding the request or notifying the user when an error occurs, are applied by the application that calls the API.

**Source code:** [guardrail_result.py](../../ai-guard-pro/ai-guard-pro/app/services/guardrail_result.py) · [guardrail_context.py](../../ai-guard-pro/ai-guard-pro/app/services/guardrail_context.py) · [guardrail_schema.py](../../ai-guard-pro/ai-guard-pro/app/schema/guardrail_schema.py)

## 4. File Inspection & Data Loss Prevention (DLP)

I implemented attached-file inspection and AI output text inspection as APIs separate from general query inspection. They combine the guardrail, which judges security risks related to enterprise confidentiality, with DLP, which handles PII detection and masking, to support normal use of documents.

```mermaid
flowchart TD
    F["Uploaded File"] --> T{"File Type"}
    T -->|"Document / Text"| E["Text Extraction / OCR when needed"]
    E --> C["Overlapping Text Chunks"]
    C --> G["Three-Stage Inspection"]
    G --> P["PII Detection and Masking"]
    P --> R["File Inspection Result"]
    T -->|"Image"| I["Multimodal Safety Inspection"]
    I --> R
    O["AI Output Text"] --> D["Output PII Detection and Masking"]
    D --> S["Output DLP Result"]
```

### File Inspection

- **Document Extraction:** Supports PDF, Word, Excel, PowerPoint, HWPX, and text formats. OCR is applied to scanned PDFs when needed. The inspection size for supported files is at most 50MB per file.
- **Chunk-based Inspection:** The extracted text is split into units of 500 characters with an overlap of 50 characters. This reduces the problem of a sentence being cut at a split boundary and becoming hard to detect. Up to 3 chunks are inspected in parallel at a time, and the rewrite is skipped.
- **Enterprise Confidentiality:** Each chunk is checked with the per-tenant security rules, attack pattern similarity, and LLM classification. If any chunk is a risk, the whole file is judged BLOCK. If there is a chunk whose inspection failed without a blocking condition, ERROR is returned.
- **Image Inspection:** A separate multimodal safety inspection is applied to image files. The text extraction and PII inspection path used for ordinary documents is not applied.

### Data Loss Prevention

PII detection and masking can be applied to the original text extracted from a document and to the output text of the AI model. Using regular expressions, the engine inspects 8 types: resident registration number, phone number, email, bank account number, credit card number, passport number, driver's license number, and IP address. It returns the detection results and the masked text.

Whether enterprise confidential information is a risk is judged by combining the per-tenant security rules, semantic similarity to registered attack patterns, and model classification, and input patterns can be masked according to the configured Stage 1 rules. In contrast, the automatic masking of file DLP and output DLP targets the implemented PII patterns. It is the role of the integrated application to use the masked-text preview and detection information returned by the file API to decide whether to send the original file and how to process it. Output DLP is not the same full three-stage inspection as for input queries. It is a separate PII inspection path.

The guardrail and DLP can be enabled individually for file inspection. DLP detection and masking results are provided separately from the file's guardrail decision, so the integrated service considers both results together.

**Source code:** [file_scan.py](../../ai-guard-pro/ai-guard-pro/app/routers/file_scan.py) · [file_service.py](../../ai-guard-pro/ai-guard-pro/app/services/file_service.py) · [file_schema.py](../../ai-guard-pro/ai-guard-pro/app/schema/file_schema.py)

## 5. Tenant-aware Policy & Database Design

Based on PostgreSQL and pgvector, the engine manages per-tenant security policies, attack pattern search data, conversation context, and inspection records. The following ERD shows the relationships among the 15 main tables used by the core inspection functions.

![AI Guard Pro — Core Inspection Data Model](images/final-system-data-model.svg)

The configuration tables are linked to `tenants` by a `tenant_id` foreign key. Attack patterns, user state, and inspection records distinguish the tenant by the `tenant_id` value and do not use a direct tenant foreign key. File inspection records use `query_id` and `scan_id` to link per-query decisions, per-file decisions, per-chunk decisions, and PII detection results. The ERD shows only the core inspection tables. Tables related to authentication tokens, prompt templates, feedback, admin accounts, training datasets, and others are omitted.

- **Tenant Security:** Verifies the JWT and registered credentials, and applies IP access restriction and rate limiting.
- **Configurable Policy:** For each tenant, it is possible to configure whether Stage 1, Stage 2, and Query Rewrite are enabled, the classification prompt, the threshold for each risk category, and the response policy. Some settings use a cache with a 5-minute TTL to reduce repeated lookups. The Stage 2 similarity threshold is currently managed in the engine settings.
- **Inspection History:** Records the decisions for queries and files, per-stage processing time, and PII detection and masking results. I structured it so that feedback can be used for false positive and false negative analysis and for improving per-tenant policies. Automatic training of and switching to a dedicated per-tenant model is a follow-up development task.

**Source code:** [models.py](../../ai-guard-pro/ai-guard-pro/app/database/models.py) · [init.sql](../../ai-guard-pro/ai-guard-pro/init.sql) · [guardrail_loader.py](../../ai-guard-pro/ai-guard-pro/app/services/guardrail_loader.py) · [security.py](../../ai-guard-pro/ai-guard-pro/app/core/security.py)

## 6. API & Integration

| Endpoint | Function |
| --- | --- |
| `POST /v1/auth/login` | Tenant authentication and access token issuance |
| `POST /v1/guardrail/check` | Query inspection and return of a structured decision |
| `POST /v1/guardrail/scan-file` | Attached-file risk inspection and DLP |
| `POST /v1/guardrail/scan-output` | AI output text DLP |
| `POST /v1/guardrail/feedback` | Registration of feedback on an inspection result |
| `POST /v1/guardrail/vector/add` · `POST /v1/guardrail/vector/search` | Attack pattern registration and similar-case search |
| `GET /v1/guardrail/logs` · `GET /v1/stats/summary` | Retrieval of inspection records and statistics |

The API separates the user application from the security inspection functions. The integrated service calls the inspection APIs it needs and applies the returned decision and masking results according to its service policy.

**Source code:** [guardrail.py](../../ai-guard-pro/ai-guard-pro/app/routers/guardrail.py) · [file_scan.py](../../ai-guard-pro/ai-guard-pro/app/routers/file_scan.py) · [auth.py](../../ai-guard-pro/ai-guard-pro/app/routers/auth.py) · [stats.py](../../ai-guard-pro/ai-guard-pro/app/routers/stats.py)

## 7. Deployment and Engineering Considerations

- **On-premises Deployment:** Placing the model files and embedding model, the vLLM server, the database, and the integrated application in the internal environment can lower dependence on external AI APIs and support isolated network operation.
- **Context and Risk Tracking:** The current engine uses conversation context for Query Rewrite and records user risk information. It does not operate as an independent session-behavior blocking stage.
- **File Coverage:** Unsupported file formats, or some files from which text could not be extracted, can be returned as PASS. Strengthening the integration policy so that uninspected files are classified separately and held is a follow-up improvement task.
- **Decision Validation:** Additionally validating that the confidence returned by the model is within the valid range (0–1) and is a finite number is a follow-up improvement task.
- **Data Protection:** Inspection records can contain sensitive original text and detection information, so in an operating environment access permissions, storage scope, and retention policy must be managed separately.

The early design is covered in [ORIGINAL-ARCHITECTURE.md](../01.%20early-development/01.%20architecture/ORIGINAL-ARCHITECTURE.md), the main technical judgments leading to the current structure in [ENGINE-EVOLUTION.md](../02.%20engine-evolution/ENGINE-EVOLUTION.md), and the performance evaluation and measurement scope of the current engine in [EVALUATION.md](EVALUATION.md), each separately.

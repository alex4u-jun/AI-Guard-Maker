# Prototype Implementation — AI Guard (2025)

**AI Guard | Wonjun Lee | Initial Prototype | May 2025**

In May 2025, I completed a web-based prototype of AI Guard so that the early design concept could be tested in practice. I built not only the risk decision model but also the user screen, the admin screen, and the functions for setting policies and checking inspection results. This document describes how that prototype actually worked and the environment I used to verify it.

## 1. Initial Prototype at a Glance

The main purpose of the prototype was to see how, for the same risky query, the original response of a general AI differed from the response with AI Guard applied, and to improve the detection policy through repeated iteration.

The user screen offered ordinary chat as well as **Compare Mode** and **Debugging Mode**. I set it up so that the original AI response to a risky query could be compared with the AI Guard response, and so that the detection result and the reason for the decision could be checked alongside them.

## 2. Implementation Structure

I built the initial prototype from a React frontend, a Node.js/Express backend, and Python processing modules. When the user screen sent the question, the conversation context, and the run mode to the backend, the Python modules processed the query and returned the result as JSON.

I set up the GPT-4o mini-based Prompt Checker and the fine-tuned small-LLM checker that I trained myself as the two risk decision paths of the early hybrid detection. The Prompt Checker applied the detection criteria flexibly according to policy, and the small-LLM checker classified the risk types it had been trained on. The Hybrid Router selected the Prompt Checker, the fine-tuned small-LLM checker, or both inspection paths according to the service policy, and passed the decision to the response handling that followed. The core of the whole structure was to judge the inspection result according to policy and decide on an appropriate response.

### Hybrid Detection Flow

The following diagram explains how the two inspection paths connect, based on the early design drawings and the model training materials.

```mermaid
flowchart TD
    A["User Interface (React)"] --> B["Query Router (Node.js / Express)"]
    B --> C["Python Processing Modules"]
    C --> O["Original AI Response (Comparison)"]
    C --> R["Query Rewrite"]
    R --> H["Hybrid Router / Policy"]
    H --> P["Prompt Checker (GPT-4o mini)"]
    H --> S["Fine-tuned sLLM Checker"]
    P --> D["Decision Maker"]
    S --> D
    D --> E["Policy-based Response"]
    E --> U["Response Comparison / Debugging"]
    O --> U
    D -.-> M["Monitor"]
    M -.->|Policy Review| H
```

### Key Processing Modules

The following are the key modules for query reconstruction, hybrid detection, and response handling.

| Module | Responsibility |
| --- | --- |
| `server.js` | Receives user requests, calls the Python module for each run mode, and returns the JSON response |
| `process_query.py` | Rewrites the query based on the conversation context, makes the risk decision, and handles the policy-based response |
| `rewrite_prompt.py` | Reconstructs the query into a form that can be judged while keeping its original meaning |
| `guardrail_prompt.py` | Defines the detection criteria for each risk type and the decision format for the GPT-4o mini-based Prompt Checker |
| `sllm_checker.py` | Runs inference on the fine-tuned sLLM and connects its structured risk type classification result |
| `hybrid_router.py` | Selects the Prompt Checker, the sLLM checker, or both inspection paths according to the service policy, and passes the decision to the policy judgment that follows |
| `_answer_prompts.py` | Defines the response policy for risky queries and normal queries |
| `original_query.py`, `compare_query.py` | Generates the original AI response and compares it with the result with AI Guard applied |

The full program structure and detailed specification, including authentication, the user interface, and common API functions, can be found in Technical References below. The training and model conversion process for the fine-tuned sLLM is documented in [FINE-TUNING.md](../02.%20fine-tuning/FINE-TUNING.md).

The initial prototype was an experimental environment that also generated the original AI response for comparison. It is therefore distinct from the current commercial inspection structure, which prevents risky queries from being sent to an external model in a real enterprise environment.

## 3. User Interface & Debugging

| Feature | Implementation | Screen |
| --- | --- | --- |
| **Compare Mode** | Shows the original AI response and the AI Guard response to the same query side by side | [Compare Mode](images/comparing-mode.png) |
| **Debugging Mode** | Shows the rewritten query (Top-Query), the risk decision, the type, the confidence, the reason for the decision, the processing time for each step, and the cost incurred | [Debugging Mode](images/debugging-mode.png) |
| **Conversation History** | Processes the query together with the earlier conversation, and supports viewing and resetting the conversation context | — |

These functions were a verification environment for comparing and analyzing the decisions of the hybrid detection. The attached screens show the user interface of the prototype. They are separate from any independent performance evaluation of a specific checker.

## 4. Administration & Testing

I built the admin screen as a development tool for changing the detection policy and checking the effect of each change.

| Feature | Implementation | Screen |
| --- | --- | --- |
| **Policy Management** | Enables or disables inspection for each risk type and sets the confidence threshold | [Policy Management](images/policy-management.png) |
| **Monitoring** | Shows accumulated queries and responses, whether each was an attack, processing time, cost incurred, and token usage | [Admin Monitoring](images/admin-monitoring.png) |
| **Test Console** | Runs a test query that is typed in directly or selected from the provided example queries, and shows the decision, the response, and the processing time | [Test Console](images/test-console.png) |

I implemented the per-risk-type policies and thresholds so that they were applied to the Python inspection modules through a JSON configuration. I designed the Routing Controller of the hybrid detection to adjust the inspection scope and the model calls by taking these policies into account along with accuracy, processing time, and cost. This made it possible to compare the results for the same query before and after a policy change.

The monitoring records can be used to analyze false positive and false negative cases and to improve the detection criteria and policies in order to raise accuracy. The example statistics used to build the screens are kept separate from actual performance evaluation results.

## 5. Manual Evaluation & Iteration

I selected test queries from the initial Excel query data and entered them by hand. I then checked whether risky queries were detected correctly, whether normal queries were restricted unnecessarily, and whether the response matched the decision.

I ran an internal manual evaluation on the same 532 queries three times, in January, March, and May 2025. I analyzed the false positives and false negatives and repeatedly improved the detection criteria, the data, and the prompts. The quantitative results and the counting criteria are summarized in [Manual Evaluation Summary](manual-evaluation-summary.pdf). This was an internal manual evaluation for developing the initial prototype. It does not represent the independent performance of either the Prompt Checker or the fine-tuned sLLM, or a benchmark of the current core engine.

## 6. Technical References

- [Original Architecture](../01.%20architecture/ORIGINAL-ARCHITECTURE.md) — the early design concept
- [Original Design Specification](../01.%20architecture/ORIGINAL-DESIGN-SPECIFICATION.md) — detailed design of each component and the module layout of all 12 files
- [Original Program Specification](original-program-specification.pdf) — the Program ID and detailed specification of each module in the early program

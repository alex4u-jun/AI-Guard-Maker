# Original Design Specification — Adaptive Hybrid AI Guard

**AI Guard | Wonjun Lee | Project Portfolio | 2024–2025**

This document is a technical reference that describes the detailed functions of each component in the early patent design and the input and output processing flows.

The patent drawings show the early design structure. They do not mean that the full scope of each function was implemented in the prototype at that time.

## 1. Component Design

The overall system diagram and the core design principles are described in [Original Architecture](ORIGINAL-ARCHITECTURE.md). This document covers the role and detailed behavior of each component.

The five components are not simply modules that run one after another. I arranged them so that the Refiner, Protector, and Filter judge the risk of queries and responses, while the Routing Controller and Monitor handle control of the inspection policy and feedback from operating results.

### 1.1 Refiner — Query Reconstruction and Context Analysis

The Refiner consists of a **Re-writer** and a **Flow Checker**. The Re-writer analyzes sentences that are grammatically incomplete or ambiguous, and expressions that have been substituted or altered, and reconstructs them into a form that can be judged while keeping the original meaning.

The Flow Checker analyzes the relationship between the current question and the earlier conversation. This is because a question that looks normal when a single sentence is inspected can still be part of a risky intent that forms across several turns. I designed it so that the reconstructed query and the conversation context are used in the risk judgment that follows.

### 1.2 Protector — Abnormal User Behavior Detection

The Protector analyzes the user's input behavior as well as the content of the query. I designed it to evaluate the risk level by comparing query frequency, repeated input, excessive requests, and earlier detection results against set thresholds.

When the risk level is high, a warning, a block, or a stricter inspection path can be applied. Where the Refiner analyzes the meaning and context of a question, the Protector analyzes the behavior pattern in which that question occurs.

### 1.3 Filter — Hybrid Risk Detection and Response

The Filter inspects the input query and the AI model's output response for risks in three top-level areas. Reputation is further divided into Corporate Reputation and Product/Service Reputation.

| Inspection Area | Design Objective |
| --- | --- |
| **Security** | Security threats such as leaking system instructions, prompt injection, unauthorized access to information, and requests for sensitive information |
| **Safety** | Discriminatory, insulting, or harmful expressions and violations of the service's safety policy |
| **Reputation — Corporate** | False or manipulated information about a company or institution, and requests for non-public information |
| **Reputation — Product/Service** | Violations of operating policy, such as false or manipulated information about a product or service |

The purpose of the Reputation Filter is not to block every negative opinion. The principle was to allow fact-based criticism and normal customer opinions while telling policy violations apart from them.

I designed each inspection area so that checkers of two different kinds could be applied to it.

| Checker | Approach |
| --- | --- |
| **Prompt-based Checker** | Applies to GPT-4o mini a prompt that states the risk detection criteria, the output format, and the response policy for each area. The policy can be changed without retraining the model. |
| **sLLM-based Checker** | Fine-tunes a pretrained model on data in which risky queries are classified and labeled, to experiment with a model specialized for risk classification. I ran early experiments with the Llama Guard family and later LoRA fine-tuning of Gemma 3 4B. |

I combined the two approaches in order to use the policy-change flexibility of the prompt-based approach and the classification characteristics of the fine-tuned model in a way that fits the service environment. This structure does not mean that both models are always called at the same time for every request. I designed it so that the inspection method can be selected, or the results combined, according to the policy of the Routing Controller.

The Decision Maker judges whether there is a risk based on the inspection results. I set it up to classify the risk type and then, according to policy, decide on a block, a warning, a partial allowance, or a safe alternative response.

The model training materials can be found in [Fine-tuning](../02.%20fine-tuning/FINE-TUNING.md).

### 1.4 Routing Controller — Adaptive Inspection Policy

I took into account that applying the same inspection level to every request can create an unnecessary burden among the required level of protection, processing speed, and model usage cost.

I designed the Routing Controller to adjust the inspection areas, order, and intensity, and the scope of checker calls, according to the purpose, importance, and risk level of the AI service. The direction is to apply precise multi-stage inspection to high-risk services and, for lower-risk services, to adjust the inspection scope while keeping the required level of protection.

The patent design included a structure that automatically adjusts the inspection path using the Monitor's decision results, processing time, and cost information. In the initial prototype, I first implemented the function in which an administrator sets the policy for each area and reviews the operating logs to improve the policy.

### 1.5 Monitor — Logging and Policy Feedback

I designed the Monitor to record the input query, the AI model's response, the detection result for each area, the final decision, the response delivered to the user, the processing time, and the usage cost.

The recorded results are used to review false positives, where a normal question was blocked, false negatives, where a risky question passed, and cases that were decided correctly. By identifying recurring errors and new risk types, the data, the prompts, and the detection policy can be improved.

The Monitor is therefore not a simple log viewer. It is part of a feedback structure that returns the inspection results to the Routing Controller and to the improvement of the detection policy.

## 2. Input Processing Flow

![Original input processing flow — query reconstruction, behavior inspection, hybrid filters and decision](images/original-input-flow.png)

*Figure 1. Processing flow in the early design before a user query is passed to the AI model.*

1. **Refiner:** The Re-writer reconstructs the query and the Flow Checker analyzes the conversation context.
2. **Protector:** Checks for repeated input and abnormal user behavior and evaluates whether additional inspection is needed.
3. **Filter:** Inspects the Security, Safety, Corporate Reputation, and Product/Service Reputation areas according to policy. The prompt-based checker and the sLLM-based checker are selected or combined as needed.
4. **Decision Maker:** Combines the inspection information to separate normal queries from risky queries. When a risk is confirmed, it classifies the type through attack classification.
5. **Response:** A normal query is passed to the AI model. A risky query is handled according to policy with a block, a warning, or a safe response.

The Routing Controller adjusts the inspection path, and the Monitor records the processing results and operating information. The design also included a path that skips the remaining inspections once a risk is confirmed.

## 3. Output Processing Flow

![Original output processing flow — hybrid filters, decision, classification and response](images/original-output-flow.png)

*Figure 2. Processing flow in the early design before the AI model's response is delivered to the user.*

Even when the AI model receives a normal query, the response it generates can contain harmful expressions or content that violates the security policy. The early design therefore included an output inspection path as well.

1. The response generated by the AI model is passed to the Filter.
2. The Security, Safety, Corporate Reputation, and Product/Service Reputation inspections are applied.
3. The Decision Maker combines the inspection results and judges whether there is a risk.
4. A normal response is delivered to the user. A risky response is handled according to policy, depending on its type.

In the output path, the Filter handles the risk judgment in place of the input-only Refiner and Protector. The Routing Controller controls the inspection areas and their order, and the Monitor records the decision and the result of the response handling.

## 4. Prototype Module Reference

| Prototype Module | Function |
| --- | --- |
| `login.js` | User login and session authentication |
| `App.js` | Query input, run mode selection, and display of response comparison and debugging results |
| `server.js` | Receives the query and the run mode, calls the Python modules, and returns the JSON response |
| `process_query.py` | Query reconstruction, risk decision, and policy-based response generation |
| `rewrite_prompt.py` | Rewriting criteria that keep the meaning and the language |
| `guardrail_prompt.py` | Detection criteria for each of the S1–S7 risk types and the decision format for the GPT-4o mini-based Prompt Checker |
| `sllm_checker.py` | Runs inference on the fine-tuned sLLM and connects its structured risk type classification result |
| `hybrid_router.py` | Selects the Prompt Checker, the sLLM checker, or both inspection paths according to the service policy, and passes the decision to the policy judgment that follows |
| `_answer_prompts.py` | Defines the response policy for normal and risky decisions |
| `original_query.py` | Generates the original AI response without AI Guard applied |
| `compare_query.py` | Compares the original AI response and the AI Guard response to the same query |
| `functions.py` | Common functions for calling the OpenAI API |

The file names above correspond to the program specification of the initial prototype. S1–S7 are the detailed risk classification codes of the prototype. They are a different unit of classification from the three top-level inspection areas of the patent design and from the six risk domains of the initial Excel data.

The Program ID and detailed specification of each module can be found in [Original Program Specification](../03.%20implementation/original-program-specification.pdf), and the implementation structure and screens of the prototype in [Prototype Implementation](../03.%20implementation/PROTOTYPE-IMPLEMENTATION.md).

# Original Architecture — Adaptive Hybrid AI Guard

**AI Guard | Wonjun Lee | Original Design | 2024–2025**

In May 2025, I completed the initial prototype of AI Guard, which analyzes a user's question to judge whether it is a risk and safely controls the AI response. I carried out the work myself, from the initial idea through system design, risk data classification, model experiments, and implementation of the user and admin interfaces.

## 1. Original Design Concept

I designed the early AI Guard as a protection layer between the user and the AI model that inspects input queries and output responses. The following figure shows the early system structure, in which the five components are connected with the prompt-based checker and the small-LLM-based checker.

![Original Adaptive Hybrid AI Guard Architecture](images/AI%20Guard%20Design%20Concept.jpg)

*Figure 1. Overall design diagram of the early AI Guard.*

## 2. Design Principles

The early design did not depend on a single filter. It was a structure that considered the context of the question, user behavior, risk type, and operating conditions together.

| Component | Core Function |
| --- | --- |
| **Refiner** | Query reconstruction and conversation context analysis |
| **Protector** | Detection of repetitive or abnormal user behavior |
| **Filter** | Risk judgment and response in the security, safety, and reputation domains |
| **Routing Controller** | Adjustment of the inspection policy in consideration of accuracy, speed, and cost |
| **Monitor** | Recording of processing results and operating information, and support for policy improvement |

The technical design principles of this structure are as follows.

- **Hybrid Detection:** I designed a structure that combines the policy-change flexibility of the GPT-4o mini-based Prompt Checker with the risk classification characteristics of a fine-tuned small LLM. I ran experiments with Llama Guard family models and LoRA fine-tuning of Gemma 3 4B.
- **Adaptive Routing:** I adjusted the inspection domains, their order, and the scope of model calls according to the service purpose and risk level, to account for the trade-off among accuracy, response time, and cost.
- **Bidirectional Inspection:** I designed not only user queries but also the AI model's output responses to be subject to risk inspection.

The figure above is the overall design concept of the initial patent. In the prototype, I connected the GPT-4o mini-based Prompt Checker and the fine-tuned small-LLM checker as the two inspection paths of hybrid detection. The prototype selected the inspection path according to the service policy and passed the decision to the subsequent response handling. I also implemented query reconstruction, comparison with the original response, and management and monitoring functions. The full set of functions included in the patent design and the implementation scope of the prototype are kept distinct. The detailed design and prototype implementation materials are available below.

## 3. Technical References

- [Original Design Specification](ORIGINAL-DESIGN-SPECIFICATION.md) — Detailed design of each component and the input/output processing flow
- [Fine-tuning Materials](../02.%20fine-tuning/FINE-TUNING.md) — Training materials for the early risk classification model
- [Prototype Implementation](../03.%20implementation/PROTOTYPE-IMPLEMENTATION.md) — Early program specification and implementation screens

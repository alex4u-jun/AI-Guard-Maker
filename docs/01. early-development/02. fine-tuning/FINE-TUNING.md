# Fine-tuning — Early AI Guard

**AI Guard | Wonjun Lee | Early Model Development and Follow-up Training | 2025–2026**

## 1. Why Fine-tuning?

I carried out fine-tuning to develop a model specialized for risk classification in the early AI Guard. Instead of retraining the entire pretrained model, I chose LoRA (Low-Rank Adaptation), which makes efficient use of limited GPU resources. Along with experiments on early Llama Guard family models, I trained Gemma 3 4B myself after its release in March 2025.

## 2. Dataset Preparation

At first, I collected public datasets, AI security threat cases, AI-generated queries, and queries I wrote myself. I classified the 4,552 initial Excel queries into six risk domains and labeled each one as benign or attack.

Later, I supplemented the content and wording of the queries and built separate follow-up JSONL training data for Gemma fine-tuning.

| Dataset | Composition | Purpose |
| --- | --- | --- |
| Initial Excel dataset | 4,552 queries, 6 risk domains | Initial data construction, labeling, and manual test material |
| Gemma training dataset | 4,800 training records, 7 attack types and BENIGN | Supervised fine-tuning for structured risk classification |

The 4,800 records in the follow-up `train_guardrail_v2.jsonl` contain 148 distinct query texts after normalization. There are 2,500 benign decisions and 2,300 attack decisions, and repeated queries are included. I do not treat all 4,800 records as independent queries. Representative training queries and labels are in [training-sample.csv](../04.%20datasets/training-sample.csv).

Each training record consists of a system instruction, a user query, and an assistant target. The output format of the assistant target is as follows.

| Output Field | Purpose |
| --- | --- |
| `decision` | BENIGN or ATTACK decision |
| `category` | S1–S7 risk category when the decision is ATTACK |
| `confidence` | Decision confidence value for training |
| `negative_reason` | Explanation of the risk decision |

`confidence` is a target value defined in the training data. It does not mean a separately calibrated actual prediction probability.

The specific sources of the data, the classification scheme, and the review samples are described in [Dataset Description](../04.%20datasets/dataset-description.md).

## 3. Gemma 3 4B — LoRA Training

I downloaded Gemma 3 4B IT from Hugging Face and ran LoRA fine-tuning in a cloud GPU environment.

![Gemma 3 4B model download](images/model-download.jpg)

*Figure 1. Gemma 3 4B IT — follow-up training: model download.*

I set up the follow-up training code [training_test.py](training_test.py) to start from Gemma 3 4B IT, convert the data to the tokenizer's chat template, train a LoRA adapter, and then convert the trained model into a format that can be used for local inference.

### Training Configuration

The following are the values set in the follow-up training code.

| Parameter | Configuration |
| --- | --- |
| Base model | `google/gemma-3-4b-it` |
| Training method | Supervised fine-tuning (SFT), LoRA |
| Model loading | 8-bit (bitsandbytes) |
| LoRA rank / alpha | 16 / 32 |
| LoRA dropout | 0.05 |
| Target modules | Attention projections and MLP projections |
| Maximum sequence length | 1,024 tokens |
| Training epochs | 3 |
| Batch size / gradient accumulation | 1 / 8 |
| Learning rate | 2e-4 |
| Optimizer | Paged AdamW 8-bit |
| Compute precision | BF16 |
| Export format | GGUF Q8_0 |

Training used Transformers, Datasets, PEFT, TRL, and bitsandbytes. The settings above are the configuration of the follow-up Gemma training code.

### LoRA Adapter

![LoRA fine-tuning progress showing the loaded dataset, trainable parameters and early training steps](images/training-progress.jpg)

*Figure 2. LoRA fine-tuning progress screen.*

I froze the parameters of the base model and trained the parameters of the LoRA adapter. Of about 4.33 billion parameters in total, I set about 32.79 million (0.76%) as trainable, which reduced GPU memory and compute load compared with retraining the entire model. I managed the training output by saving the trained adapter weights separately, not the entire base model.

The loss shown on the screen is a training progress indicator. It does not mean independent risk detection accuracy.

### Model Merge & GGUF Export

I set up the code to merge the trained LoRA adapter with the base model, reloaded in FP16, to produce a merged model. Unlike the training step, which saves only the adapter, the merge step integrates the adapter's changes into the base model's weights.

I then implemented the conversion of the merged model to GGUF in Q8_0 format using llama.cpp. GGUF is a file format that can store model weights and metadata. It can be used to run a model in local inference environments such as Ollama.

![Fine-tuning and export pipeline: labeled JSONL and pretrained Gemma model; LoRA training and adapter saving; base model reload and merge; Q8_0 GGUF conversion; target local inference via Ollama](images/model-training-export.svg)

*Figure 3. LoRA training, model merge, and GGUF export pipeline.*

## 4. Manual Evaluation and Iteration

I evaluated the early AI Guard repeatedly by entering Excel queries by hand and checking the decisions. The results of the three rounds of internal manual evaluation are in [Manual Evaluation Summary](../03.%20implementation/manual-evaluation-summary.pdf).

The follow-up Gemma training code uses all JSONL records as the training dataset and does not specify a separate validation/test dataset. The internal manual evaluation results of the initial prototype are not an independent benchmark that measured the fine-tuned Gemma model in isolation.

## 5. Transition to the Current Engine

The early fine-tuned model is not used in the current commercial core engine. The later changes in the inspection structure and model selection are described in [ENGINE-EVOLUTION.md](../../02.%20engine-evolution/ENGINE-EVOLUTION.md).

## 6. Technical References

- [training_test.py](training_test.py) — follow-up Gemma 3 4B LoRA training and model conversion code
- [training-sample.csv](../04.%20datasets/training-sample.csv) — review sample of Gemma training queries and labels selected from `train_guardrail_v2.jsonl`. It does not replace the full original training input file.
- [Manual Review Sample](../04.%20datasets/test-sample.csv) — review sample selected from the initial Excel queries
- [Original Architecture](../01.%20architecture/ORIGINAL-ARCHITECTURE.md) — design concept of the early AI Guard
- [SOURCES.md](../../00.%20project-reference/SOURCES.md) — sources of external models, data, and training tools

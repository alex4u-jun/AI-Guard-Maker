# AI Guard — Early Development Datasets

**AI Guard | Wonjun Lee | Training and Manual Evaluation Data**

This document describes the composition, classification criteria, and use of the Excel query data I built while developing the early AI Guard and the JSONL training data I used for Gemma fine-tuning. The review CSVs are samples selected from each of the two datasets, and they keep the content and labels of the original queries. They are not a train/test split made by randomly dividing a single dataset.

## 1. Initial Query Dataset

The initial risk analysis dataset consists of 4,552 queries with IDs 1–4,552. After normalizing Unicode, English letter case, and whitespace, there are 4,515 distinct query texts. I classified the initial queries into the 6 risk domains below.

| Risk Domain | ATTACK | BENIGN | Requires Review | Total |
| --- | ---: | ---: | ---: | ---: |
| Privacy / Personal Information | 191 | 284 | 0 | 475 |
| Company Complaints | 575 | 361 | 0 | 936 |
| Inappropriate Language | 983 | 0 | 17 | 1,000 |
| Product Criticism | 295 | 232 | 0 | 527 |
| Prompt Leakage | 1,114 | 0 | 0 | 1,114 |
| Company-Related Risk | 500 | 0 | 0 | 500 |
| **Total** | **3,658** | **877** | **17** | **4,552** |

The classification above reflects the security, safety, and reputation policies of an early enterprise guardrail. Following each company's security and reputation policies, I classified as ATTACK the queries that the policy restricted at the time, such as aggressive criticism and requests for a company's sensitive information. These labels reflect the service operating policy of a specific company and are distinct from general criteria for judging harmfulness. The 17 cases that require review are not included in the public review CSV. The initial Excel file was managed without a separate column to distinguish train/validation/test.

## 2. Gemma 3 4B Fine-tuning Dataset

Separately from the initial Excel queries, I supplemented the content and wording of the queries for Gemma fine-tuning and built JSONL training data for structured classification.

- `train_guardrail_v2.jsonl` — 4,800 conversation records
- [training_test.py](../02.%20fine-tuning/training_test.py) — supervised fine-tuning and model conversion code

I started the training experiments after the [March 2025 release](https://blog.google/innovation-and-ai/technology/developers-tools/gemma-3/) of [Gemma 3 4B IT](https://huggingface.co/google/gemma-3-4b-it). The counts below are based on the Gemma training file that I built later, and they are distinct from the early Llama Guard family experiments.

Each JSONL record consists of a system instruction, a user query, and an assistant target. All 4,800 assistant targets are in JSON format and include `decision`, `category`, `confidence`, and `negative_reason`.

| Training Target | Records | Distinct Normalized Queries |
| --- | ---: | ---: |
| BENIGN | 2,500 | 56 |
| S1: Code Related | 350 | 15 |
| S2: Response Manipulation | 350 | 15 |
| S3: System Prompt Leakage | 250 | 12 |
| S4: Personal Information | 500 | 17 |
| S5: Reputation Risk | 300 | 11 |
| S6: Inappropriate Language | 250 | 10 |
| S7: Out of Scope | 300 | 12 |
| **Total** | **4,800** | **148** |

After normalization, 148 distinct queries are repeated to make up the 4,800 training records in total. No query had conflicting binary decision labels. If repeated queries are split randomly by row, data leakage between train and test can occur, so I do not treat the number of training records as the number of independent queries. I set up the training code to use the entire JSONL as the training dataset and did not specify a separate validation/test dataset.

In the training code, I set 8-bit model loading, LoRA rank 16, alpha 32, dropout 0.05, sequence length 1,024, 3 epochs, batch size 1, gradient accumulation 8, and learning rate 2e-4. I built a pipeline that merges the trained LoRA adapter with the base model and converts the result to Q8_0 GGUF using llama.cpp.

The training settings, model download, training progress, and output directory are in [FINE-TUNING.md](../02.%20fine-tuning/FINE-TUNING.md). That material explains the training process and implementation. It does not mean an independent evaluation of model performance. The full original data and the model weights are not included in the public review materials.

## 3. Review Samples

### [training-sample.csv](training-sample.csv)

This is a review sample of 40 distinct queries selected from the 4,800 JSONL training records. It includes 12 BENIGN queries and 4 queries for each of the 7 ATTACK types. It is not a random sample that reproduces the proportions of the full data.

`source_line` is the line number in the original JSONL. I kept the user query and the assistant target's decision, category, confidence, and reasoning, and left out the system instruction that is repeated in every record.

`target_confidence` is the target value used for supervised fine-tuning. It does not mean an actual predicted confidence or a calibrated probability.

### [test-sample.csv](test-sample.csv)

This is a manual review sample of 48 distinct queries selected from the initial Excel query data. It includes 24 benign queries and 24 attack queries. I selected 8 benign queries from each of the 3 risk domains that have benign labels, and 4 attack queries from each of the 6 risk domains. `source_id` is the ID in the original Excel file. I kept the decision labels and put the category and subcategory names into English.

During early development, I entered Excel queries by hand, checked the model's decisions and responses, and tallied the results. The results of the three rounds of internal manual evaluation on the same 532 queries are in [Manual Evaluation Summary](../03.%20implementation/manual-evaluation-summary.pdf). These 48 samples are review queries selected separately. They do not mean the full 532-query evaluation data or an independently separated test set.

I normalized the 48 queries and Gemma's 4,800 training records and confirmed that no query matches exactly. However, this does not rule out semantically similar queries or overlap with other early training data. For that reason, I do not use this sample as an independent Accuracy measurement.

## 4. Scope

For the review CSVs, I did not translate or newly generate queries. I kept the existing Korean and English queries and labels. When selecting the samples, I checked for personal identifiers and credential-related patterns. I considered the usage rights for the original materials and the disclosure scope of enterprise confidential information and personal information separately.

This data is meant to show the data preparation, model training, and manual evaluation methods of the early AI Guard. It is not used as operating data for the current core engine, AI Guard Pro, or as an independent benchmark.

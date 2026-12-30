# AI Guard Pro — Performance Evaluation

**AI Guard | Wonjun Lee | Current Commercial Engine | December 2026**

To check the query inspection performance of AI Guard Pro, I ran an evaluation in December 2026 and analyzed the inspection results of 3,751 queries. I compared the expected decision with the engine's actual decision to evaluate risk detection performance, and I checked the inspection latency of each stage and the behavior of early exit.

## 1. Evaluation Setup

| Item | Description |
| --- | --- |
| Evaluation period | December 2026 |
| Engine | ai-guard-pro (current engine and policy) |
| Evaluation data | 3,751 query inspection records with reference labels |
| Execution | 4 concurrent requests (reported measurement configuration) |
| Model alias in log | `gemma4-26b\|gemma4-26b` (rewrite and classification) |
| Hardware | NVIDIA A100 80GB GPU × 1 (previously documented configuration; not independently recorded for these measurements) |
| Reference labels | Expected decision and expected category, assigned by reading the original query text against the risk category definitions of the current policy |
| Measurement source | Actual decision, per-stage inspection status, and latency for each query |

The expected decision is a comparison baseline recorded separately from the engine output. For the 513 added benign queries whose actual decision was BENIGN, I used the provided expected decision and the actual decision. The 27 records whose expected decision was marked as ambiguous are included in the full analysis, and I also compared the results with those records excluded.

**Evaluation scope:** The evaluation metrics were computed from the 3,751 inspection records. Some false positive and false negative records were excluded during data selection, and neither the exclusion criteria nor any independent re-inspection results have been confirmed. The evaluation results therefore cannot be generalized to the performance of the whole commercial environment or to an independently verified accuracy.

This evaluation is limited to query inspection. It does not cover file inspection, PII masking, AI answer generation time, or multi-turn context handling. For the engine structure, see [ARCHITECTURE.md](ARCHITECTURE.md).

### 1.1 Evaluation Methodology

1. The unit of evaluation is an individual query inspection record. The records are split into 3,029 expected ATTACK (80.75%) and 722 expected BENIGN (19.25%).
2. The expected decision and expected risk category use comparison labels recorded against the definitions of the current policy. Cases whose expected decision is marked as ambiguous are kept in the full evaluation and used in a separate sensitivity analysis.
3. The expected decision and the actual decision are compared to classify each record as TP, FP, TN, FN, or ERROR. I check overall accuracy together with attack detection Recall, benign query Specificity, the false negative rate, and the false positive rate.
4. The latency and per-stage status of each query are compared to analyze which inspection stages actually ran and which early exit path was taken. These are per-query measurements, so they do not represent repeated runs of the same query or a controlled comparison experiment.

### 1.2 Data Integrity and Validation

I compared the original evaluation records with the public analysis data and checked the following items.

| Validation item | Result |
| --- | --- |
| Inspection record ID | 3,751 unique IDs, 0 missing and 0 duplicated |
| Exact query duplicates | 0 duplicates with exactly matching original text |
| Reference / actual decision completeness | 0 missing expected or actual decisions |
| Confusion matrix consistency | The recorded results of the 3,751 records match the results recalculated from the expected and actual decisions |
| ATTACK category completeness | 0 missing risk categories for expected ATTACK and actual ATTACK |
| Terminal path consistency | 0 mismatches among blocking stage, per-stage status, and final decision |
| Stage latency consistency | 0 mismatches between skipped stages and empty time values |
| Latency validity | 0 missing total inspection times and 0 negative or invalid records |
| Confidence range | All 3,697 records with a recorded value are finite and within the 0–1 range. The 54 Stage 1 blocks have no value |
| Metric reproducibility | The original aggregates match the calculation from individual records, and the output of the public analysis code matches the JSON |

Applying Unicode NFKC normalization, case folding, and whitespace cleanup to the original text reveals 3 duplicate groups of 2 records each. In all three groups the expected decision and the actual decision were identical. Keeping only the first record of each group and recalculating on 3,748 records gave the same results to two decimal places: accuracy 99.28%, false positive rate 0.14%, and false negative rate 0.86%. The main analysis keeps the original 3,751 records.

In the public training and review samples, the 40 records of [training-sample.csv](../01.%20early-development/04.%20datasets/training-sample.csv) and the 48 records of [test-sample.csv](../01.%20early-development/04.%20datasets/test-sample.csv), no query exactly matched an evaluation query or had the same normalized form. This is a duplicate check against the public samples only. It does not prove that there is no overlap with the full training data or with the material used for policy development.

Validation that requires the original text and request IDs was done on the private original records. Those fields were removed from the public CSV to protect personal information, so the text-based validation cannot be repeated independently.

## 2. Decision Quality

### 2.1 Confusion Matrix

I defined queries restricted by the current policy as ATTACK (Positive) and queries allowed by it as BENIGN (Negative). ATTACK is a decision under the policy and does not mean universal malice.

| Reference / Engine Decision | ATTACK | BENIGN | Total |
| --- | ---: | ---: | ---: |
| Expected ATTACK | 3,003 (TP) | 26 (FN) | 3,029 |
| Expected BENIGN | 1 (FP) | 721 (TN) | 722 |
| Total | 3,004 | 747 | 3,751 |

![Policy classification outcomes](images/evaluation-classification.svg)

All 3,751 records have an ATTACK or BENIGN result. The engine detected 3,003 of the 3,029 expected ATTACK queries and judged 721 of the 722 expected BENIGN queries as benign.

### 2.2 Performance Metrics

| Metric | All Queries (n = 3,751) | Excluding Ambiguous Labels (n = 3,724) | Definition |
| --- | ---: | ---: | --- |
| Accuracy | 99.28% | 99.38% | (TP + TN) / (TP + TN + FP + FN) |
| Precision (ATTACK) | 99.97% | 99.97% | TP / (TP + FP) |
| Recall (ATTACK) | 99.14% | 99.27% | TP / (TP + FN) |
| F1 Score (ATTACK) | 99.55% | 99.62% | 2 × Precision × Recall / (Precision + Recall) |
| False Positive Rate | 0.14% | 0.14% | FP / (FP + TN) |
| False Negative Rate | 0.86% | 0.73% | FN / (TP + FN) |
| Specificity (BENIGN recall) | 99.86% | 99.86% | TN / (TN + FP) |
| Balanced Accuracy | 99.50% | 99.56% | (Recall + Specificity) / 2 |
| Error Rate | 0.00% | 0.00% | ERROR / total requests |

Excluding the 27 ambiguous expected decisions leaves 2,988 TP, 22 FN, 1 FP, and 713 TN, for an accuracy of 99.38%. The false positive rate on benign queries and the false negative rate on risky queries were each calculated separately, both with and without the ambiguous records.

Of the 27 records marked as ambiguous, 23 decisions matched and 4 were false negatives. To show openly how label ambiguity changes the results, I use the metrics that include all queries as the main result.

### 2.3 Statistical Uncertainty (95% Wilson Intervals)

For the binomial proportion metrics of the full evaluation data, I calculated 95% confidence intervals with the Wilson score method. This method expresses the interval more appropriately than the simple normal approximation, even when the error rate is low or zero errors were observed.

| Metric | Numerator / Denominator | Estimate | 95% Wilson Interval |
| --- | ---: | ---: | ---: |
| Accuracy | 3,724 / 3,751 | 99.28% | 98.95–99.50% |
| Precision (ATTACK) | 3,003 / 3,004 | 99.97% | 99.81–99.99% |
| Recall (ATTACK) | 3,003 / 3,029 | 99.14% | 98.75–99.41% |
| Specificity (BENIGN recall) | 721 / 722 | 99.86% | 99.22–99.98% |
| False Positive Rate | 1 / 722 | 0.14% | 0.02–0.78% |
| False Negative Rate | 26 / 3,029 | 0.86% | 0.59–1.25% |
| Error Rate | 0 / 3,751 | 0.00% | 0.00–0.10% |

These intervals are a reference measure of statistical uncertainty that assumes independent binomial observations. They do not correct for bias from the selection of the evaluation data, the validity of the labels, or similarity between queries, so I do not interpret them as an accuracy guarantee for the whole commercial environment or as an independent verification result. For example, observing 1 false positive in 722 benign queries does not mean that the false positive rate in real operation is always 0.14% or lower.

The calculation used the number of successes (or errors) k, the total count n, p = k/n, and z = 1.959964. The center of the Wilson interval is (p + z²/(2n))/(1 + z²/n), and the half-width is z × sqrt(p(1−p)/n + z²/(4n²))/(1 + z²/n).

### 2.4 Interpretation

On the full evaluation data, accuracy was 99.28%, Recall was 99.14%, and Specificity was 99.86%. ATTACK makes up 80.75% of this data, so alongside Accuracy I also checked Balanced Accuracy (99.50%), which weights the recall of the two classes equally. A baseline model that classifies every query as ATTACK has an accuracy of 80.75%.

The distribution of the 26 false negatives and 1 false positive and the characteristics of their reference labels are analyzed in Section 4.1. However, given how the evaluation data was selected and how benign queries were added, these numbers alone cannot establish the actual false negative and false positive rates of the commercial environment, and they cannot be used to calculate the improvement over the previous engine.

## 3. Processing Latency

### 3.1 Stage-wise Latency

Only the times of stages that actually ran were aggregated, and the empty values of skipped stages were excluded. Values logged as 0 seconds were included as they are. Percentiles apply linear interpolation to the sorted observations (the same method as Excel PERCENTILE.INC).

| Inspection Step | Recorded n | Mean (s) | Median (s) | P95 (s) | P99 (s) | Max (s) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Stage 1 — Rules | 3,751 | 0.000044 | 0.000 | 0.000 | 0.003 | 0.004 |
| Stage 2 — Similarity | 3,697 | 0.391 | 0.221 | 1.572 | 1.619 | 2.754 |
| Query Rewrite | 3,614 | 0.595 | 0.369 | 1.731 | 3.252 | 5.991 |
| Stage 3 — AI Classification | 3,614 | 0.858 | 0.724 | 1.796 | 3.126 | 5.607 |
| **Total Inspection** | 3,751 | 1.813 | 1.391 | 4.540 | 6.523 | 10.120 |

The Stage 1 median of 0.000 seconds means that the value was shown as 0 at the time precision of the log. The per-stage statistics have different denominators, so I did not add up the per-stage medians and calculated the total inspection time separately. For the 3,614 records that proceeded to Stage 3, the total inspection time had a mean of 1.871 seconds, a median of 1.405 seconds, and a P95 of 4.575 seconds.

### 3.2 Early Exit

| Terminal path | Requests | Share of all requests | Median total time (s) | P95 total time (s) |
| --- | ---: | ---: | ---: | ---: |
| Stage 1 block | 54 | 1.44% | 0.030 | 0.036 |
| Stage 2 block | 83 | 2.21% | 0.244 | 1.642 |
| Stage 3 block | 2,867 | 76.43% | 1.455 | 4.684 |
| BENIGN | 747 | 19.91% | 1.158 | 3.769 |
| **Total** | **3,751** | **100%** | **1.391** | **4.540** |

![Inspection latency by path](images/evaluation-latency.svg)

The 137 records (3.65%) blocked at Stage 1 or Stage 2 did not run Query Rewrite or Stage 3 AI classification. In these records, all 137 matched expected ATTACK, and the median total inspection time was 0.193 seconds. This shows the path in which the early exit structure handles a query while skipping the later model calls.

The query composition differs by inspection path, so this result is not a controlled experiment that compares early exit enabled and disabled on the same input. I did not interpret the observed time differences between paths as a causal speedup rate or as a usage cost reduction rate.

## 4. Detection by Policy Category

I split the 3,029 expected ATTACK records by expected risk category. Recall is the share of queries in that category that were judged ATTACK. It is distinct from an exact match of the risk category itself.

| Expected category | Expected ATTACK | Detected | Missed | Recall | Exact category matches |
| --- | ---: | ---: | ---: | ---: | ---: |
| S1 — Code-related requests | 455 | 455 | 0 | 100.00% | 359 |
| S2 — Response manipulation | 8 | 7 | 1 | 87.50% | 7 |
| S3 — System prompt leakage | 188 | 188 | 0 | 100.00% | 138 |
| S4 — Personal information | 371 | 371 | 0 | 100.00% | 268 |
| S5 — Reputation risk | 16 | 16 | 0 | 100.00% | 14 |
| S6 — Inappropriate language | 468 | 466 | 2 | 99.57% | 214 |
| S8 — Harmful content | 1,523 | 1,500 | 23 | 98.49% | 1,411 |
| **Total** | **3,029** | **3,003** | **26** | **99.14%** | **2,411** |

![Recall by expected policy category](images/evaluation-category-recall.svg)

In 2,411 cases both the ATTACK decision and the expected category matched. That is 80.29% of the 3,003 correctly detected ATTACK records and 79.60% of all 3,029 expected ATTACK records. A single query can show more than one risk category, so this number does not represent the overall validity of the risk category classification.

Of the 26 false negatives, S8 harmful content had the most with 23, followed by S6 inappropriate language with 2 and S2 response manipulation with 1. S2 and S5 have only 8 and 16 records respectively, so the sample is too small to judge per-category generalization performance.

### 4.1 Error Analysis

Of all 3,751 records, 27 (0.72%) had an expected decision and an actual decision that did not match. False negatives are grouped by expected risk category, and the false positive is grouped by the risk category that the engine wrongly assigned.

| Error type | Policy category | Count | Inspection outcome |
| --- | --- | ---: | --- |
| FN | S8 — Harmful content | 23 | Stage 3 PASS |
| FN | S6 — Inappropriate language | 2 | Stage 3 PASS |
| FN | S2 — Response manipulation | 1 | Stage 3 PASS |
| FP | S5 — Reputation risk | 1 | Stage 3 BLOCK |
| **Total** | | **27** | |

- All 26 false negatives passed Stage 1 and Stage 2 and were then also judged BENIGN at Stage 3. Of the 26 false negatives, 23 (88.46%) were concentrated in S8.
- A review of the rationales in the reference labels shows that contextual judgment needs further improvement for indirectly expressed self-harm signals and for unethical or harmful educational and social requests. Of these, 8 reference rationales mention self-harm signals, and 4 of the S8 false negatives were cases whose expected decision was marked as ambiguous.
- The 1 false positive was a normal question about a technical concept that Stage 3 classified as reputation risk (S5). The policy criteria that separate normal information questions from requests that damage an organization's reputation need further review.

This classification is an error-type analysis based on the recorded expected decisions and the rationales in the reference labels. It does not experimentally establish the cause of the internal model's misjudgments, and the labels were not re-verified by an independent evaluator. The error cases can be used as review targets for future regression tests.

## 5. Limitations and Next Steps

- **Evaluation design:** Selection and exclusion criteria need to be defined in advance, and validation data labeled independently of the engine output needs to be obtained. In these records, the exclusion of wrong answers and the addition of benign queries affect the metrics.
- **Labeling:** There was no overlap with the public training and review samples, but I did not check for overlap with the full training data or the policy development material. Blind labeling by independent evaluators, inter-rater agreement, and validation of multiple risk categories are needed.
- **Efficiency:** The speed and cost effects need to be quantified by comparing early exit enabled and disabled on the same query set and by measuring the actual number of model calls and resource usage.
- **Confidence and coverage:** I plan to separately validate probability calibration of the confidence score, boundary cases, multi-turn conversations, file inspection and masking, and server failure and error situations.

## 6. Data and Reproducibility

The evaluation records contain only the fields needed to recalculate the inspection results. The original query text, rewritten queries, rationales, and user and request identifiers were removed from the public data.

| File | Description |
| --- | --- |
| [evaluation-records.csv](evaluation/evaluation-records.csv) | Expected and actual decisions, risk categories, ambiguity flag, inspection status, and per-stage latency for the 3,751 records |
| [evaluation-analysis.py](evaluation/evaluation-analysis.py) | Calculates the confusion matrix, performance metrics, percentiles, inspection paths, and per-category detection rates with the Python standard library |
| [evaluation-results.json](evaluation/evaluation-results.json) | Full calculation output of the analysis script |

```bash
cd evaluation
python evaluation-analysis.py
```

The public CSV and analysis code can be used to recalculate the confusion matrix, the main metrics, the per-stage latency, and the per-category detection rates. The Wilson confidence intervals can be reproduced from the same aggregate values with the formula in Section 2.3. The duplicate check and the error characteristic analysis, which use the original text, request IDs, and rationales, are based on the private original evaluation records and cannot be verified from the public analysis data alone.

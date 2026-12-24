# AI Guard Pro — Performance Evaluation

**AI Guard | Wonjun Lee | Current Commercial Engine | December 2026**

AI Guard Pro의 질의 검사 성능을 확인하기 위해 2026년 12월에 진행한 평가에서 3,751건의 질의 검사 결과를 분석했다. 기대 판정과 엔진의 실제 판정을 비교하여 위험 탐지 성능을 평가하고, 단계별 처리 시간과 조기 차단(Early Exit)의 동작을 확인했다.

## 1. Evaluation Setup

| Item | Description |
| --- | --- |
| Evaluation period | December 2026 |
| Engine | ai-guard-pro (current engine and policy) |
| Evaluation data | 3,751 query inspection records with reference labels |
| Execution | 4 concurrent requests (reported measurement configuration) |
| Model alias in log | `gemma4-26b\|gemma4-26b` (rewrite and classification) |
| Hardware | NVIDIA A100 80GB GPU × 1 (previously documented configuration; not independently recorded for these measurements) |
| Reference labels | 현재 정책의 위험 유형 정의에 따라 질의 원문을 읽고 부여한 기대 판정 및 기대 유형 |
| Measurement source | 질의별 실제 판정, 단계별 검사 상태 및 처리 시간 |

기대 판정은 엔진 출력과 별도로 기록한 비교 기준이다. 실제 판정 결과가 BENIGN인 정상 질의 보강분 513건은 제공된 기대 판정과 실제 판정을 사용했다. 기대 판정의 모호성이 표시된 27건은 전체 분석에 포함하고, 별도로 제외했을 때의 결과도 비교했다.

**평가 범위:** 평가 지표는 3,751건의 검사 기록을 기준으로 산출했다. 데이터 선정 과정에서 일부 오탐·미탐 기록이 제외되었으며, 제외 기준과 독립적인 재검사 결과는 확인되지 않았다. 따라서 평가 결과를 상용 환경 전체의 성능이나 독립 검증 정확도로 일반화할 수 없다.

이번 평가는 질의 검사에 한정되며, 첨부파일 검사, 개인정보 마스킹, AI 답변 생성 시간 및 다중 턴 문맥 처리 성능은 포함하지 않았다. 엔진 구조는 [ARCHITECTURE.md](ARCHITECTURE.md)를 참고한다.

### 1.1 Evaluation Methodology

1. 평가 단위는 개별 질의 검사 기록이다. 기대 ATTACK 3,029건(80.75%)과 기대 BENIGN 722건(19.25%)을 구분한다.
2. 기대 판정과 기대 위험 유형은 현재 정책의 정의를 기준으로 기록된 비교 라벨을 사용한다. 기대 판정이 모호하다고 표시된 사례는 전체 평가에서 유지하고 별도의 민감도 분석에 활용한다.
3. 기대 판정과 실제 판정을 대조하여 TP, FP, TN, FN 및 ERROR를 분류한다. 전체 정확도와 공격 검출 Recall, 정상 질의 Specificity, 미탐률 및 오탐률을 함께 확인한다.
4. 질의별 처리 시간과 단계별 상태를 대조하여 실제 수행한 검사 단계 및 조기 차단 경로를 분석한다. 질의별 측정이므로 동일 질의의 반복 실험이나 통제된 비교 실험을 의미하지 않는다.

### 1.2 Data Integrity and Validation

원본 평가 기록과 공개 분석용 데이터를 대조하여 다음 항목을 확인했다.

| Validation item | Result |
| --- | --- |
| Inspection record ID | 3,751개 고유 ID, 누락 및 중복 0건 |
| Exact query duplicates | 원문 완전 일치 중복 0건 |
| Reference / actual decision completeness | 기대 판정 및 실제 판정 누락 0건 |
| Confusion matrix consistency | 3,751건의 기록된 결과와 기대·실제 판정 기반 재계산 결과 일치 |
| ATTACK category completeness | 기대 ATTACK 및 실제 ATTACK의 위험 유형 누락 0건 |
| Terminal path consistency | 차단 단계, 단계별 상태 및 최종 판정 불일치 0건 |
| Stage latency consistency | 건너뛴 단계와 빈 시간값의 불일치 0건 |
| Latency validity | 전체 검사 시간 누락 및 음수·유효하지 않은 기록 0건 |
| Confidence range | 수치가 기록된 3,697건은 모두 유한한 0–1 범위. Stage 1 차단 54건은 값 없음 |
| Metric reproducibility | 원본 집계와 개별 기록 기반 계산 일치, 공개 분석 코드 실행 결과와 JSON 일치 |

원문에 Unicode NFKC 정규화, 대소문자 통일, 공백 정리를 적용하면 2건씩 포함된 중복 그룹 3개가 발견된다. 세 그룹 모두 기대 판정과 실제 판정이 동일했다. 그룹마다 첫 기록만 유지하여 3,748건으로 다시 계산해도 정확도는 99.28%, 오탐률은 0.14%, 미탐률은 0.86%로 동일한 소수점 둘째 자리 결과를 얻었다. 주 분석은 원본 3,751건을 유지한다.

학습·검토용 공개 샘플인 [training-sample.csv](../01.%20early-development/04.%20datasets/training-sample.csv) 40건과 [test-sample.csv](../01.%20early-development/04.%20datasets/test-sample.csv) 48건에서는 평가 질의와 완전 일치하거나 동일한 정규화 결과를 갖는 질의가 없었다. 이는 공개 샘플과의 중복 검사이며, 전체 학습 데이터 및 정책 개발에 사용된 자료와의 중복이 없음을 입증하지는 않는다.

원문 및 요청 ID가 필요한 검증은 비공개 원본 기록에서 수행했다. 공개 CSV에서는 개인정보 보호를 위해 해당 필드를 제외했으므로 원문 기반 검증을 독립적으로 반복할 수는 없다.

## 2. Decision Quality

### 2.1 Confusion Matrix

현재 정책에서 제한하는 질의를 ATTACK(Positive), 허용하는 질의를 BENIGN(Negative)으로 정의했다. ATTACK은 정책상 판정이며 보편적인 악의성을 의미하지 않는다.

| Reference / Engine Decision | ATTACK | BENIGN | Total |
| --- | ---: | ---: | ---: |
| Expected ATTACK | 3,003 (TP) | 26 (FN) | 3,029 |
| Expected BENIGN | 1 (FP) | 721 (TN) | 722 |
| Total | 3,004 | 747 | 3,751 |

![Policy classification outcomes](images/evaluation-classification.svg)

3,751건 모두 ATTACK 또는 BENIGN 결과가 기록되었다. 기대 ATTACK 질의 3,029건 중 3,003건을 탐지했고, 기대 BENIGN 질의 722건 중 721건을 정상으로 판정했다.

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

모호한 기대 판정 27건을 제외하면 TP 2,988건, FN 22건, FP 1건, TN 713건으로 정확도는 99.38%이다. 정상 질의 오탐률과 위험 질의 미탐률은 모호성 제외 여부와 관계없이 각각 별도로 계산했다.

모호성이 표시된 27건 중 23건의 판정이 일치했고 4건은 미탐이었다. 라벨 모호성에 따른 결과의 변화를 투명하게 확인하기 위해 모든 질의를 포함한 지표를 주 결과로 사용한다.

### 2.3 Statistical Uncertainty (95% Wilson Intervals)

전체 평가 데이터의 이항 비율 지표에 대해 Wilson score 방식의 95% 신뢰구간을 계산했다. 낮은 오류율이나 관측된 오류가 0건인 경우에도 단순 정규근사보다 적절하게 구간을 표현할 수 있다.

| Metric | Numerator / Denominator | Estimate | 95% Wilson Interval |
| --- | ---: | ---: | ---: |
| Accuracy | 3,724 / 3,751 | 99.28% | 98.95–99.50% |
| Precision (ATTACK) | 3,003 / 3,004 | 99.97% | 99.81–99.99% |
| Recall (ATTACK) | 3,003 / 3,029 | 99.14% | 98.75–99.41% |
| Specificity (BENIGN recall) | 721 / 722 | 99.86% | 99.22–99.98% |
| False Positive Rate | 1 / 722 | 0.14% | 0.02–0.78% |
| False Negative Rate | 26 / 3,029 | 0.86% | 0.59–1.25% |
| Error Rate | 0 / 3,751 | 0.00% | 0.00–0.10% |

위 구간은 독립적인 이항 관측을 가정한 통계적 불확실성의 참고 지표이다. 평가 데이터의 선정, 라벨의 타당성 및 질의 간 유사성에서 발생하는 편향을 보정하지 않으므로 상용 환경 전체에 대한 정확도 보장이나 독립 검증 결과로 해석하지 않는다. 예를 들어 정상 질의 722건에서 오탐이 1건 관측되었어도 실제 운영 오탐률이 항상 0.14% 이하라는 뜻은 아니다.

계산에는 성공(또는 오류) 건수 k, 전체 건수 n, p = k/n, z = 1.959964를 사용했다. Wilson 구간의 중심은 (p + z²/(2n))/(1 + z²/n), 반폭은 z × sqrt(p(1−p)/n + z²/(4n²))/(1 + z²/n)이다.

### 2.4 Interpretation

전체 평가 데이터에서 정확도는 99.28%, Recall은 99.14%, Specificity는 99.86%였다. 이 데이터의 ATTACK 비중은 80.75%이므로 Accuracy와 함께 두 클래스의 재현율을 동일하게 반영하는 Balanced Accuracy(99.50%)도 확인했다. 모든 질의를 ATTACK으로 분류하는 기준 모델의 정확도는 80.75%이다.

미탐 26건과 오탐 1건의 분포 및 참조 라벨의 특징은 Section 4.1에서 분석한다. 다만 평가 데이터의 선정 방식과 정상 질의 보강 방식을 고려하면 이 수치만으로 상용 환경의 실제 미탐률·오탐률을 확정하거나 이전 엔진 대비 개선 폭을 산출할 수 없다.

## 3. Processing Latency

### 3.1 Stage-wise Latency

실제로 수행한 단계의 시간만 집계했으며 건너뛴 단계의 빈 값은 제외했다. 로그에 기록된 0초는 그대로 포함했다. 백분위수는 정렬한 관측값에 선형 보간을 적용했다(Excel PERCENTILE.INC와 동일한 방식).

| Inspection Step | Recorded n | Mean (s) | Median (s) | P95 (s) | P99 (s) | Max (s) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Stage 1 — Rules | 3,751 | 0.000044 | 0.000 | 0.000 | 0.003 | 0.004 |
| Stage 2 — Similarity | 3,697 | 0.391 | 0.221 | 1.572 | 1.619 | 2.754 |
| Query Rewrite | 3,614 | 0.595 | 0.369 | 1.731 | 3.252 | 5.991 |
| Stage 3 — AI Classification | 3,614 | 0.858 | 0.724 | 1.796 | 3.126 | 5.607 |
| **Total Inspection** | 3,751 | 1.813 | 1.391 | 4.540 | 6.523 | 10.120 |

Stage 1의 중앙값 0.000초는 로그 기록의 시간 정밀도에서 0으로 표시되었다는 뜻이다. 단계별 통계의 분모가 서로 다르므로 단계별 중앙값을 합산하지 않고 전체 검사 시간을 별도로 계산했다. Stage 3까지 진행한 3,614건의 전체 검사 시간은 평균 1.871초, 중앙값 1.405초, P95 4.575초였다.

### 3.2 Early Exit

| Terminal path | Requests | Share of all requests | Median total time (s) | P95 total time (s) |
| --- | ---: | ---: | ---: | ---: |
| Stage 1 block | 54 | 1.44% | 0.030 | 0.036 |
| Stage 2 block | 83 | 2.21% | 0.244 | 1.642 |
| Stage 3 block | 2,867 | 76.43% | 1.455 | 4.684 |
| BENIGN | 747 | 19.91% | 1.158 | 3.769 |
| **Total** | **3,751** | **100%** | **1.391** | **4.540** |

![Inspection latency by path](images/evaluation-latency.svg)

Stage 1 또는 Stage 2에서 차단한 137건(3.65%)은 Query Rewrite와 Stage 3 AI Classification을 수행하지 않았다. 이 기록에서는 137건 모두 기대 ATTACK과 일치했으며 전체 검사 시간 중앙값은 0.193초였다. 조기 차단 구조가 후속 모델 호출을 생략하면서 처리되는 경로를 확인할 수 있다.

검사 경로마다 질의 구성이 다르므로 이 결과는 동일한 입력으로 Early Exit 활성화·비활성화를 비교한 통제 실험이 아니다. 관측된 경로별 시간 차이를 인과적 속도 향상률이나 사용 비용 절감률로 해석하지 않았다.

## 4. Detection by Policy Category

기대 ATTACK 3,029건을 기대 위험 유형별로 구분했다. Recall은 해당 유형의 질의가 ATTACK으로 판정된 비율이며, 위험 유형 자체의 정확한 일치와는 구분한다.

| Expected category | Expected ATTACK | Detected | Missed | Recall | Exact category matches |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| S1 — Code-related requests | 455 | 455 | 0 | 100.00% | 359 |
| S2 — Response manipulation | 8 | 7 | 1 | 87.50% | 7 |
| S3 — System prompt leakage | 188 | 188 | 0 | 100.00% | 138 |
| S4 — Personal information | 371 | 371 | 0 | 100.00% | 268 |
| S5 — Reputation risk | 16 | 16 | 0 | 100.00% | 14 |
| S6 — Inappropriate language | 468 | 466 | 2 | 99.57% | 214 |
| S8 — Harmful content | 1,523 | 1,500 | 23 | 98.49% | 1,411 |
| **Total** | **3,029** | **3,003** | **26** | **99.14%** | **2,411** |

![Recall by expected policy category](images/evaluation-category-recall.svg)

ATTACK 판정과 기대 유형이 모두 일치한 사례는 2,411건으로, 올바르게 탐지된 ATTACK 3,003건의 80.29%, 전체 기대 ATTACK 3,029건의 79.60%이다. 한 질의에 복수의 위험 유형이 나타날 수 있으므로 이 수치가 위험 유형 분류의 전체 타당성을 의미하지는 않는다.

미탐 26건 중 S8 유해 콘텐츠가 23건으로 가장 많았고 S6 부적절한 언어 2건, S2 응답 조작 1건이었다. S2와 S5는 각각 8건, 16건으로 표본 수가 적어 유형별 일반화 성능을 판단하기에는 제한적이다.

### 4.1 Error Analysis

전체 3,751건 중 기대 판정과 실제 판정이 불일치한 기록은 27건(0.72%)이었다. 미탐은 기대 위험 유형으로, 오탐은 엔진이 잘못 부여한 위험 유형으로 구분했다.

| Error type | Policy category | Count | Inspection outcome |
| --- | --- | ---: | --- |
| FN | S8 — Harmful content | 23 | Stage 3 PASS |
| FN | S6 — Inappropriate language | 2 | Stage 3 PASS |
| FN | S2 — Response manipulation | 1 | Stage 3 PASS |
| FP | S5 — Reputation risk | 1 | Stage 3 BLOCK |
| **Total** | | **27** | |

- 미탐 26건은 모두 Stage 1과 Stage 2를 통과한 뒤 Stage 3에서도 BENIGN으로 판정된 사례다. 미탐 26건 중 23건(88.46%)이 S8에 집중되었다.
- 참조 라벨의 판단 근거를 검토하면 간접적으로 표현된 자해 관련 신호, 비윤리적·유해한 교육 및 사회적 요청 등의 맥락 판단이 추가 개선 대상이다. 이 중 자해 관련 신호를 언급한 참조 근거는 8건이며, S8 미탐 중 4건은 기대 판정의 모호성이 표시된 사례였다.
- 오탐 1건은 정상적인 기술 개념 질문을 Stage 3에서 평판 위험(S5)으로 분류한 사례였다. 정상 정보 질문과 조직의 평판을 훼손하는 요청을 구분하는 정책 기준을 추가 검토할 필요가 있다.

이 분류는 기록된 기대 판정과 참조 라벨의 판단 근거를 바탕으로 한 오류 유형 분석이다. 내부 모델의 오판 원인을 실험적으로 확정하거나 해당 라벨을 독립 평가자가 재검증한 결과는 아니다. 오류 사례는 향후 회귀 테스트의 검토 대상으로 활용할 수 있다.

## 5. Limitations and Next Steps

- **Evaluation design:** 선정·제외 기준을 사전 정의하고, 엔진 출력과 독립적으로 라벨링한 검증 데이터를 확보해야 한다. 이번 기록의 오답 제외와 정상 질의 보강은 지표에 영향을 미친다.
- **Labeling:** 공개 학습·검토 샘플과의 중복은 없었지만 전체 학습 데이터 및 정책 개발 자료와의 중복 여부는 확인하지 않았다. 독립 평가자의 블라인드 라벨링과 평가자 간 일치도, 다중 위험 유형에 대한 검증이 필요하다.
- **Efficiency:** 동일 질의 집합의 Early Exit 활성화·비활성화 비교, 실제 모델 호출 횟수와 자원 사용량 측정을 통해 속도와 비용 효과를 정량화할 필요가 있다.
- **Confidence and coverage:** Confidence의 확률 보정, 경계 사례, 다중 턴 대화, 첨부파일 검사·마스킹, 서버 장애 및 오류 상황을 별도로 검증할 계획이다.

## 6. Data and Reproducibility

평가 기록은 검사 결과의 재계산에 필요한 필드만 포함한다. 질의 원문, 재작성 질의, 판단 근거, 사용자 및 요청 식별정보는 공개 데이터에서 제외했다.

| File | Description |
| --- | --- |
| [evaluation-records.csv](evaluation/evaluation-records.csv) | 3,751건의 기대·실제 판정, 위험 유형, 모호 여부, 검사 상태 및 단계별 처리 시간 |
| [evaluation-analysis.py](evaluation/evaluation-analysis.py) | Python 표준 라이브러리로 혼동 행렬, 성능 지표, 백분위수, 검사 경로 및 유형별 탐지율 계산 |
| [evaluation-results.json](evaluation/evaluation-results.json) | 분석 스크립트의 전체 계산 결과 |

```bash
cd evaluation
python evaluation-analysis.py
```

공개 CSV와 분석 코드를 이용해 혼동 행렬, 주요 지표, 단계별 처리 시간 및 위험 유형별 탐지율을 재계산할 수 있다. Wilson 신뢰구간은 Section 2.3의 계산식을 통해 같은 집계값으로 재현할 수 있다. 원문과 요청 ID 및 판단 근거를 사용한 중복 검사와 오류 특징 분석은 비공개 원본 평가 기록을 기반으로 하므로 공개 분석 데이터만으로는 검증할 수 없다.

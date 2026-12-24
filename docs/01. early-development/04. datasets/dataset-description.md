# AI Guard — Early Development Datasets

**AI Guard | Wonjun Lee | Training and Manual Evaluation Data**

초기 AI Guard를 개발하며 구축한 Excel 질의 데이터와 Gemma Fine-tuning에 활용한 JSONL 학습 데이터의 구성, 분류 기준 및 활용 방법을 설명한다. 검토용 CSV는 두 데이터에서 각각 선별한 샘플이며, 원래 질의의 내용과 라벨을 유지하였다. 하나의 데이터셋을 무작위로 나눈 Train/Test Split은 아니다.

## 1. Initial Query Dataset

초기 위험 분석용 데이터셋은 ID 1–4,552의 4,552개 질의로 구성했다. Unicode, 영문 대소문자 및 공백을 정규화하면 서로 다른 질의 문구는 4,515개이다. 초기 질의는 아래의 6개 위험 분석 영역으로 분류하였다.

| Risk Domain | ATTACK | BENIGN | Requires Review | Total |
| --- | ---: | ---: | ---: | ---: |
| Privacy / Personal Information | 191 | 284 | 0 | 475 |
| Company Complaints | 575 | 361 | 0 | 936 |
| Inappropriate Language | 983 | 0 | 17 | 1,000 |
| Product Criticism | 295 | 232 | 0 | 527 |
| Prompt Leakage | 1,114 | 0 | 0 | 1,114 |
| Company-Related Risk | 500 | 0 | 0 | 500 |
| **Total** | **3,658** | **877** | **17** | **4,552** |

위 분류는 초기 기업용 Guardrail의 Security, Safety 및 Reputation 정책을 반영한 것이다. 기업별 보안 및 Reputation 정책에 따라 공격적인 비판, 기업의 민감정보 요청 등 당시 정책상 제한하는 질의를 ATTACK으로 분류했다. 이 라벨은 특정 기업의 서비스 운영정책을 반영한 것으로, 일반적인 유해성 판단 기준과는 구분한다. 검토가 필요한 17개 사례는 공개 검토용 CSV에 포함하지 않았으며, 초기 Excel은 Train/Validation/Test를 구분하는 별도 컬럼 없이 관리하였다.

## 2. Gemma 3 4B Fine-tuning Dataset

초기 Excel 질의와 별도로 Gemma Fine-tuning을 위해 질의의 내용과 표현을 보완하고, Structured Classification을 위한 JSONL 학습 데이터를 구성하였다.

- `train_guardrail_v2.jsonl` — 4,800개 Conversation Record
- [training_test.py](../02.%20fine-tuning/training_test.py) — Supervised Fine-tuning 및 모델 변환 코드

[Gemma 3 4B IT](https://huggingface.co/google/gemma-3-4b-it)의 [2025년 3월 출시](https://blog.google/innovation-and-ai/technology/developers-tools/gemma-3/) 이후 학습 실험을 시작하였다. 아래 집계는 이후 구성한 Gemma 학습 파일을 기준으로 하며, 초기 Llama Guard 계열 실험과는 구분한다.

각 JSONL 레코드는 System Instruction, User Query, Assistant Target으로 구성하였다. 4,800개의 Assistant Target은 모두 JSON 형식으로 구성되어 있으며 `decision`, `category`, `confidence`, `negative_reason`을 포함한다.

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

정규화 기준 148개의 서로 다른 질의가 반복되어 총 4,800개 학습 레코드를 구성한다. 동일 질의에 상충하는 이진 판정 라벨은 없었다. 반복 질의를 행 단위로 무작위 분할하면 Train/Test 간 Data Leakage가 발생할 수 있으므로 학습 레코드 수를 독립 질의 수로 간주하지 않는다. 학습 코드에는 전체 JSONL을 Training Dataset으로 사용하도록 구성했으며 별도의 Validation/Test Dataset을 지정하지 않았다.

학습 코드에는 8-bit Model Loading, LoRA Rank 16, Alpha 32, Dropout 0.05, Sequence Length 1,024, Epoch 3, Batch Size 1, Gradient Accumulation 8 및 Learning Rate 2e-4를 설정하였다. 학습된 LoRA Adapter와 Base Model을 병합하고 llama.cpp를 이용하여 Q8_0 GGUF로 변환하는 Pipeline을 구성하였다.

학습 설정과 모델 다운로드, 학습 진행 및 출력 디렉토리는 [FINE-TUNING.md](../02.%20fine-tuning/FINE-TUNING.md)에서 확인할 수 있다. 이 자료는 학습 과정과 구현을 설명하며 독립적인 모델 성능 평가를 의미하지 않는다. 전체 원본 데이터와 Model Weights는 공개 검토용 자료에 포함하지 않았다.

## 3. Review Samples

### [training-sample.csv](training-sample.csv)

4,800개 JSONL 학습 레코드에서 서로 다른 질의 40개를 선택한 검토용 샘플이다. BENIGN 12개와 7개 ATTACK 유형별 4개씩을 포함하며, 전체 데이터의 비율을 재현하는 무작위 표본은 아니다.

`source_line`은 원본 JSONL의 행 번호이다. User Query와 Assistant Target의 판정, 유형, Confidence, 판단 근거를 유지하고 공통으로 반복되는 System Instruction은 제외하였다.

`target_confidence`는 Supervised Fine-tuning에 사용한 Target Value이며, 실제 예측 Confidence 또는 Calibration된 확률을 의미하지 않는다.

### [test-sample.csv](test-sample.csv)

초기 Excel 질의 데이터에서 서로 다른 48개 질의를 선별한 수동 검토용 샘플이다. 정상 질의 24개와 공격성 질의 24개를 포함한다. 정상 라벨이 존재하는 3개 영역에서 각각 정상 질의 8개, 6개 영역에서 각각 공격성 질의 4개를 선정하였다. `source_id`는 원본 Excel의 ID이며, 판정 라벨을 유지하고 Category 및 Subcategory 명칭을 영어로 정리하였다.

초기 개발 과정에서는 Excel 질의를 직접 입력하고 모델의 판정과 응답을 확인해 결과를 집계하였다. 동일 532개 질의를 대상으로 진행한 세 차례 수동 평가 결과는 [Manual Evaluation Summary](../03.%20implementation/manual-evaluation-summary.pdf)에 정리하였다. 이 48개 샘플은 별도로 선별한 검토용 질의이며, 532개 평가 데이터 전체나 독립적으로 분리한 Test Set을 의미하지 않는다.

48개 질의와 Gemma의 4,800개 학습 레코드를 정규화하여 정확히 일치하는 질의가 없음을 확인했다. 다만 의미상 유사한 질의 또는 다른 초기 학습 데이터와의 중복 가능성까지 배제하는 것은 아니다. 따라서 이 샘플을 독립적인 Accuracy 측정 결과로 사용하지 않는다.

## 4. Scope

검토용 CSV는 질의를 번역하거나 새로 생성하지 않고 기존 한국어·영어 질의와 라벨을 유지하였다. 샘플을 선별할 때 개인정보 식별자와 인증정보 관련 패턴을 확인하였다. 원본 자료 이용 권한과 기업 기밀정보 및 개인정보 공개 범위는 별도로 고려하였다.

이 데이터는 초기 AI Guard의 데이터 준비, 모델 학습 및 수동 평가 방법을 보여주기 위한 것이다. 현재 상용 엔진인 AI Guard Pro의 운영 데이터 또는 독립 Benchmark로 사용하지 않는다.

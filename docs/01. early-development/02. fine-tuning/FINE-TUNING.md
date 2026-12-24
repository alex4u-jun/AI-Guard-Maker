# Fine-tuning — Early AI Guard

**AI Guard | Wonjun Lee | Early Model Development and Follow-up Training | 2025–2026**

## 1. Why Fine-tuning?

초기 AI Guard의 위험 분류에 특화된 모델을 개발하기 위해 Fine-tuning을 진행했다. 기존 Pretrained Model 전체를 재학습하는 대신 제한된 GPU 자원을 효율적으로 활용할 수 있는 LoRA(Low-Rank Adaptation)를 선택했다. 초기 Llama Guard 계열 모델에 대한 실험과 함께 2025년 3월 출시 이후 Gemma 3 4B를 직접 학습했다.

## 2. Dataset Preparation

초기에는 공개 데이터셋, AI 보안 위협 사례, AI를 활용해 생성한 질의 및 직접 작성한 질의를 수집했다. 4,552개의 초기 Excel 질의를 여섯 영역으로 분류하고 정상·공격 여부를 라벨링했다.

이후 질의의 내용과 표현을 보완하여 Gemma Fine-tuning을 위한 후속 JSONL 학습 데이터를 별도로 구성했다.

| Dataset | Composition | Purpose |
| --- | --- | --- |
| Initial Excel dataset | 4,552개 질의, 6개 위험 분석 영역 | 초기 데이터 구축, 라벨링 및 수동 테스트 자료 |
| Gemma training dataset | 4,800개 학습 레코드, 7개 공격 유형 및 BENIGN | Structured risk classification을 위한 Supervised Fine-tuning |

후속 `train_guardrail_v2.jsonl`의 4,800개 레코드는 정규화 기준 148개의 서로 다른 질의 문구를 포함한다. 정상 판정은 2,500개, 공격 판정은 2,300개이며 반복 질의가 포함되어 있다. 4,800개 레코드를 모두 독립적인 질의로 간주하지 않는다. 대표 학습 질의와 라벨은 [training-sample.csv](../04.%20datasets/training-sample.csv)에서 확인할 수 있다.

각 학습 레코드는 System Instruction, User Query 및 Assistant Target으로 구성되며, Assistant Target의 출력 형식은 다음과 같다.

| Output Field | Purpose |
| --- | --- |
| `decision` | BENIGN 또는 ATTACK 판정 |
| `category` | 공격 판정 시 S1–S7 위험 유형 |
| `confidence` | 학습용 판단 신뢰도 값 |
| `negative_reason` | 위험 판단에 대한 설명 |

`confidence`는 학습 데이터에 정의한 Target Value이며, 별도로 보정된 실제 예측 확률을 의미하지 않는다.

데이터의 구체적인 출처, 분류 체계 및 검토용 샘플은 [Dataset Description](../04.%20datasets/dataset-description.md)에 정리했다.

## 3. Gemma 3 4B — LoRA Training

Gemma 3 4B IT를 Hugging Face에서 다운로드하고 Cloud GPU 환경에서 LoRA Fine-tuning을 진행했다.

![Gemma 3 4B model download](images/model-download.jpg)

*Figure 1. Gemma 3 4B IT — Follow-up Training: Model Download.*

후속 학습 코드 [training_test.py](training_test.py)는 Gemma 3 4B IT를 기반으로 데이터를 Tokenizer의 Chat Template에 맞춰 변환한 후 LoRA Adapter를 학습하고, 학습 모델을 Local Inference에 활용할 수 있는 형식으로 변환하도록 구성했다.

### Training Configuration

다음은 후속 학습 코드에 설정한 값이다.

| Parameter | Configuration |
| --- | --- |
| Base Model | `google/gemma-3-4b-it` |
| Training Method | Supervised Fine-tuning (SFT), LoRA |
| Model Loading | 8-bit (bitsandbytes) |
| LoRA Rank / Alpha | 16 / 32 |
| LoRA Dropout | 0.05 |
| Target Modules | Attention projections and MLP projections |
| Maximum Sequence Length | 1,024 tokens |
| Training Epochs | 3 |
| Batch Size / Gradient Accumulation | 1 / 8 |
| Learning Rate | 2e-4 |
| Optimizer | Paged AdamW 8-bit |
| Compute Precision | BF16 |
| Export Format | GGUF Q8_0 |

학습에는 Transformers, Datasets, PEFT, TRL 및 bitsandbytes를 사용했다. 위 설정은 후속 Gemma 학습 코드의 Configuration이다.

### LoRA Adapter

![LoRA fine-tuning progress showing the loaded dataset, trainable parameters and early training steps](images/training-progress.jpg)

*Figure 2. LoRA Fine-tuning 진행 화면.*

기존 Base Model의 Parameter를 고정하고 LoRA Adapter의 Parameter를 학습했다. 전체 약 43.3억 개의 Parameter 중 약 3,279만 개(0.76%)를 학습 대상으로 설정하여 전체 모델을 재학습하는 것보다 GPU 메모리와 연산 부담을 줄였다. 학습 결과는 Base Model 전체가 아닌 학습된 Adapter Weight를 별도로 저장하는 방식으로 관리했다.

화면에 나타난 Loss는 학습 진행 지표이며 독립적인 위험 탐지 정확도를 의미하지 않는다.

### Model Merge & GGUF Export

학습된 LoRA Adapter를 FP16으로 다시 불러온 Base Model과 병합하여 Merged Model을 생성하도록 구성했다. Adapter만 저장하는 학습 단계와 달리 병합 단계에서는 Adapter의 변경 내용이 Base Model의 Weight에 통합된다.

이후 llama.cpp를 이용하여 병합된 모델을 Q8_0 형식의 GGUF로 변환하도록 구현했다. GGUF는 모델 Weight와 Metadata를 저장할 수 있는 파일 형식으로, Ollama 등 Local Inference 환경에서 모델을 실행하는 데 활용할 수 있다.

![Fine-tuning and export pipeline: labeled JSONL and pretrained Gemma model; LoRA training and adapter saving; base model reload and merge; Q8_0 GGUF conversion; target local inference via Ollama](images/model-training-export.svg)

*Figure 3. LoRA Training, Model Merge, and GGUF Export Pipeline.*

## 4. Manual Evaluation and Iteration

Excel 질의를 직접 입력하고 판정 결과를 확인하는 방식으로 초기 AI Guard를 반복적으로 평가하였다. 세 차례의 자체 평가 결과는 [Manual Evaluation Summary](../03.%20implementation/manual-evaluation-summary.pdf)에 정리했다.

후속 Gemma 학습 코드는 전체 JSONL 레코드를 Training Dataset으로 사용하며 별도의 Validation/Test Dataset을 지정하지 않았다. 초기 시제품의 수동 평가 결과는 Fine-tuned Gemma 모델만을 분리해 측정한 독립 Benchmark가 아니다.

## 5. Transition to the Current Engine

초기 Fine-tuned Model은 현재 상용 핵심 엔진에서 사용하지 않는다. 이후 검사 구조와 모델 선택의 변화 과정은 [ENGINE-EVOLUTION.md](../../02.%20engine-evolution/ENGINE-EVOLUTION.md)에 정리했다.

## 6. Technical References

- [training_test.py](training_test.py) — 후속 Gemma 3 4B LoRA 학습 및 모델 변환 코드
- [training-sample.csv](../04.%20datasets/training-sample.csv) — `train_guardrail_v2.jsonl`에서 선별한 Gemma 학습 질의 및 라벨 검토용 샘플. 원본 학습 입력 파일 전체를 대체하지 않는다.
- [Manual Review Sample](../04.%20datasets/test-sample.csv) — 초기 Excel 질의에서 선별한 검토용 샘플
- [Original Architecture](../01.%20architecture/ORIGINAL-ARCHITECTURE.md) — 초기 AI Guard 설계 개념
- [SOURCES.md](../../00.%20project-reference/SOURCES.md) — 외부 모델, 데이터 및 학습 도구 출처

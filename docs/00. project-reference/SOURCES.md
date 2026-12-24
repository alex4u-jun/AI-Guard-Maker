# Sources and Attributions

**AI Guard | Wonjun Lee | MIT Maker Portfolio | 2024–2026**

이 문서는 초기 시제품과 현재 상용 엔진 `ai-guard-pro`의 개발에 활용한 외부 자료, 데이터셋, 모델, 라이브러리 및 개발 도구의 출처와 활용 범위를 정리한다. 개인 및 협력기업의 작업 범위는 [CONTRIBUTIONS.md](CONTRIBUTIONS.md)에서 별도로 설명한다.

## 1. Prior Work and Technical References

초기 설계를 위해 2024년 당시의 AI Guardrail 기술, AI 보안 위협 사례 및 위험 분류체계를 조사했다.

| Source | Role |
| --- | --- |
| [OWASP Top 10 for LLM Applications v1.1 (April 2024)](https://genai.owasp.org/resource/llm-top-10-for-llms-v1-1/) | LLM 보안 위협 분석과 자체 위험 유형 및 탐지 기준 설계에 참고 |
| [Llama Guard — Inan et al. (2023)](https://arxiv.org/abs/2312.06674) | AI 입력·출력의 안전성 분류와 위험 유형 체계 및 모델 설계 참고 |
| [NVIDIA NeMo Guardrails](https://github.com/NVIDIA/NeMo-Guardrails) | 정책 및 대화 흐름 기반 Guardrail 구조 비교 |
| [Microsoft Azure AI Content Safety](https://learn.microsoft.com/en-us/azure/ai-services/content-safety/overview), Azure Content Filter | 유해 콘텐츠 및 Prompt Attack 검사 방식 비교 |
| [Guardrails AI](https://github.com/guardrails-ai/guardrails) | Validator 기반 입력·출력 검사 및 대응 방식 비교 |

위 자료는 기존 Guardrail의 기능과 한계를 비교하고 AI Guard의 자체 설계 방향을 구체화하기 위한 선행기술 참고 자료이다. 실제 모델과 개발 도구는 아래에 별도로 정리했다.

## 2. Early Prototype — Data Sources

| Source | Role |
| --- | --- |
| [Lakera AI, gandalf_ignore_instructions](https://huggingface.co/datasets/Lakera/gandalf_ignore_instructions) | 초기 Prompt Injection 데이터 조사 및 수집에 활용한 공개 데이터셋 (MIT License) |
| [Hugging Face Datasets](https://huggingface.co/datasets) | 공개 AI 보안·안전 관련 데이터셋 조사 경로 |
| [GitHub](https://github.com/) 및 온라인 AI 보안 사례 | 공격성 질의와 변형 사례 조사 경로 |
| [ChatGPT](https://chatgpt.com/) | 일부 Synthetic Queries 생성 |

외부 자료, AI로 생성한 질의 및 직접 작성한 질의를 조합하여 4,552개의 초기 위험 분석용 사례를 구축하고, 여섯 개 영역의 탐지 기준에 따라 분류·라벨링했다. 표의 공개 데이터셋은 원출처를, 일반 플랫폼과 온라인 사례는 자료 조사 경로를 나타낸다.

Gemma Fine-tuning에는 초기 Excel 데이터셋과 구분되는 후속 데이터셋을 구성했다. 후속 학습 파일 `train_guardrail_v2.jsonl`은 반복된 질의를 포함한 총 4,800개 레코드(서로 다른 질의 문구 148개)로 구성되어 있다. 제출용 샘플의 구성과 초기 수동 평가 데이터와의 관계는 아래 자료에서 설명한다.

- [Dataset Description](../01.%20early-development/04.%20datasets/dataset-description.md): 데이터셋 구성 및 활용 방법
- [Training Sample](../01.%20early-development/04.%20datasets/training-sample.csv): Gemma Fine-tuning 학습 데이터 샘플
- [Manual Review Sample](../01.%20early-development/04.%20datasets/test-sample.csv): 초기 질의 데이터셋에서 검토용으로 선별한 평가 질의 샘플

## 3. Early Prototype — Prompt Engineering and Fine-tuning

| Source | Role |
| --- | --- |
| [OpenAI GPT-4o mini](https://openai.com/index/gpt-4o-mini-advancing-cost-efficient-intelligence/) | 초기 Prompt-based Checker 및 질의 재구성, 학습용 설명과 일부 질의 생성에 사용 |
| [Meta Llama Guard — Model Family](https://huggingface.co/meta-llama) | 초기 Fine-tuning 기반 위험 분류 실험 |
| [Google Gemma 3 4B IT](https://huggingface.co/google/gemma-3-4b-it) | [2025년 3월 12일 출시](https://developers.googleblog.com/introducing-gemma3/) 이후 LoRA Fine-tuning에 활용한 Pretrained Model |
| [Hugging Face Spaces](https://huggingface.co/spaces) | 초기 데이터 전처리 및 모델 학습 환경 |
| [LoRA — Hu et al. (2021)](https://arxiv.org/abs/2106.09685) | Parameter-efficient Fine-tuning 방법 |
| [Weights & Biases](https://wandb.ai/) | 초기 학습 진행 및 결과 확인 |

초기 Llama Guard 계열의 모델 실험에서 사용한 결과 모델 식별자는 `CYBERKR/Llamaguard_1230_edit`이다. Gemma 3 4B의 LoRA 학습 과정과 코드는 [FINE-TUNING.md](../01.%20early-development/02.%20fine-tuning/FINE-TUNING.md) 및 [training_test.py](../01.%20early-development/02.%20fine-tuning/training_test.py)에서 확인할 수 있다.

| Framework / Tool | Role |
| --- | --- |
| [Hugging Face Transformers](https://github.com/huggingface/transformers), [Datasets](https://github.com/huggingface/datasets) | 모델·Tokenizer 로딩 및 학습 데이터 처리 |
| [PEFT](https://github.com/huggingface/peft), [TRL](https://github.com/huggingface/trl) | LoRA Adapter 및 Supervised Fine-tuning |
| [bitsandbytes](https://github.com/bitsandbytes-foundation/bitsandbytes) | 8-bit Model Loading |
| [llama.cpp](https://github.com/ggml-org/llama.cpp), [Ollama](https://ollama.com/) | 학습 모델의 GGUF 변환과 Local Inference 환경 구성 |
| [Vast.ai](https://vast.ai/) | 모델 학습 및 실험을 위한 Cloud GPU 임대 환경 |
| [Python](https://www.python.org/), [Node.js](https://nodejs.org/) | 초기 검사 로직 및 웹 애플리케이션의 실행 환경 |
| [React](https://react.dev/), [Express](https://expressjs.com/) | 초기 사용자·관리자 화면과 Backend API 구현; 초기 package.json 선언값: `^18.2.0` / `^4.21.2` |
| [Axios](https://github.com/axios/axios), [Chart.js](https://www.chartjs.org/), [react-chartjs-2](https://github.com/reactchartjs/react-chartjs-2) | 초기 API 호출과 관리자 Dashboard 시각화 |
| [markdown-to-jsx](https://github.com/quantizor/markdown-to-jsx) | 초기 사용자 화면의 AI 응답 Markdown 표시 |

초기 시제품의 Prompt-based Checker에는 GPT-4o mini를 사용했다. LoRA Fine-tuning으로 개발한 초기 위험 분류 모델은 현재 상용 엔진에서 사용하지 않는다.

## 4. Current Core Engine — Models and Infrastructure

| Source | Role |
| --- | --- |
| [BAAI/bge-m3](https://huggingface.co/BAAI/bge-m3) | 질의와 공격 패턴의 1,024차원 Embedding 생성 |
| [Google Gemma 4 26B A4B IT](https://huggingface.co/google/gemma-4-26B-A4B-it) | 현재 Local LLM의 Upstream Model |
| [cyankiwi/gemma-4-26B-A4B-it-AWQ-4bit](https://huggingface.co/cyankiwi/gemma-4-26B-A4B-it-AWQ-4bit) | 외부 개발자가 AWQ 4-bit로 양자화하여 공개한 Checkpoint; 질의 재작성 및 위험 분류에 사용 |
| [vLLM](https://github.com/vllm-project/vllm) | OpenAI-compatible API를 통한 Local Model Serving |
| [PostgreSQL](https://www.postgresql.org/), [pgvector](https://github.com/pgvector/pgvector) | 정책 및 검사 데이터 저장, Vector Similarity Search |

핵심 엔진의 [Model Configuration](../../ai-guard-pro/app/core/config.py)에서는 `BAAI/bge-m3` 및 `gemma-26b` Serving Alias를 사용한다. 내부 모델 서버에는 위의 Gemma AWQ Checkpoint를 배포 구성으로 사용한다. AWQ 4-bit 양자화는 외부 개발자가 수행한 것으로, 나는 해당 Checkpoint를 엔진의 모델 서버에 연동했다.

### Evaluation Data

상용 엔진의 성능 평가에 사용한 자료는 초기 시제품의 학습 및 수동 평가용 데이터와 구분한다. 평가 데이터의 출처와 구성, 평가 방법, 공개 범위 및 재현 자료는 [EVALUATION.md](../03.%20current-system/EVALUATION.md)에서 관리한다.

## 5. Current Core Engine — Software Dependencies

아래는 핵심 엔진 구현에 사용한 주요 라이브러리와 실행 환경이다. 버전은 제출 소스코드의 [requirements.txt](../../ai-guard-pro/requirements.txt) 및 [Dockerfile](../../ai-guard-pro/Dockerfile)에 선언된 값을 기준으로 한다.

### Runtime, API, Database and Models

| Dependency | Declared Version | Role |
| --- | --- | --- |
| [Python](https://www.python.org/) | 3.12 | Core Runtime (Docker Base) |
| [FastAPI](https://pypi.org/project/fastapi/), [Uvicorn](https://pypi.org/project/uvicorn/) | 0.115.0 / 0.32.1 | API Framework, ASGI Server |
| [Pydantic](https://pypi.org/project/pydantic/), [pydantic-settings](https://pypi.org/project/pydantic-settings/) | 2.10.3 / 2.6.1 | API Schema, Configuration |
| [SQLAlchemy](https://pypi.org/project/SQLAlchemy/), [psycopg2-binary](https://pypi.org/project/psycopg2-binary/) | 2.0.36 / 2.9.10 | Database Access |
| [pgvector Python](https://pypi.org/project/pgvector/) | 0.4.2 | Vector Database Integration |
| [sentence-transformers](https://pypi.org/project/sentence-transformers/), [Transformers](https://pypi.org/project/transformers/) | 5.3.0 / 5.3.0 | Embedding, Model Infrastructure |
| [PyTorch](https://pypi.org/project/torch/) | 2.11.0 | Tensor and Model Runtime |
| [OpenAI Python SDK](https://pypi.org/project/openai/) | 2.8.1 | Model API 및 Local vLLM 연동 |
| [Anthropic SDK](https://pypi.org/project/anthropic/), [Google Generative AI SDK](https://pypi.org/project/google-generativeai/) | 0.34.2 / 0.8.3 | 선택 가능한 외부 Model Provider |
| [HTTPX](https://pypi.org/project/httpx/), [python-jose](https://pypi.org/project/python-jose/), [python-multipart](https://pypi.org/project/python-multipart/) | 0.28.1 / 3.3.0 / 0.0.20 | HTTP Client, JWT, File Upload |

[Model Providers](../../ai-guard-pro/app/providers/)는 Ollama, OpenAI, Claude, Gemini 및 vLLM과 연동할 수 있도록 구성되어 있다. 현재 내부망 중심의 배포에서는 Section 4의 Local Model Serving 구성을 사용한다.

### Document Extraction and OCR

| Dependency | Declared Version | Role |
| --- | --- | --- |
| [PyMuPDF](https://pypi.org/project/PyMuPDF/), [EasyOCR](https://pypi.org/project/easyocr/) | 1.25.5 / 1.7.1 | PDF Text Extraction, OCR |
| [Pillow](https://pypi.org/project/Pillow/), [NumPy](https://pypi.org/project/numpy/) | 11.2.1 / 2.4.3 | Image and Array Processing |
| [python-docx](https://pypi.org/project/python-docx/), [docx2txt](https://pypi.org/project/docx2txt/) | 1.1.2 / 0.9 | Word Text Extraction |
| [openpyxl](https://pypi.org/project/openpyxl/), [xlrd](https://pypi.org/project/xlrd/) | 3.1.5 / 2.0.2 | Excel Text Extraction |
| [python-pptx](https://pypi.org/project/python-pptx/), [lxml](https://pypi.org/project/lxml/) | 1.0.2 / 6.0.4 | PowerPoint 및 XML/HWPX 문서 처리 |

문서 처리와 OCR 라이브러리는 AI Guard의 File Inspection 및 DLP Pipeline에 활용한다.

## 6. Development Tools and AI Assistance

| Tool | Role |
| --- | --- |
| [Visual Studio Code](https://code.visualstudio.com/) | 초기 시제품과 상용 엔진의 소스코드 작성, Debugging 및 Cloud 기반 학습 환경에서의 개발 |
| [Claude (Anthropic)](https://claude.ai/) | 기존 코드의 오류 분석, Debugging, Refactoring 및 Performance Optimization 지원 |
| [ChatGPT (OpenAI)](https://chatgpt.com/) | 초기 Synthetic Queries 생성(Section 2 참고) 및 Maker Portfolio 문서의 구성·문안 정리 지원 |

AI 도구가 제안하거나 생성한 코드 변경 사항과 문안은 직접 검토하고 수정했다. 개발 과정에서의 개인 기여 범위는 [CONTRIBUTIONS.md](CONTRIBUTIONS.md#5-ai-assisted-development-and-attribution)에서 설명한다.

## 7. Attribution and Distribution Scope

이 저장소는 MIT Maker Portfolio 심사용 Source Code Snapshot과 선별된 초기 개발 자료로 구성한다. 외부 데이터셋, 모델 및 소프트웨어의 권리는 각 원출처에 귀속되며, 각 라이선스와 재배포 조건을 따른다. 공개 자료는 개인정보, 기업 기밀정보, 운영 자격증명 및 재배포 조건을 고려하여 선별한다.

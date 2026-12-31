# AI Guard

**AI Guard | Wonjun Lee | MIT Maker Portfolio | 2024–2026**

나는 AI 서비스의 보안 위협, 유해한 응답 및 민감정보 유출에 대응하기 위해 AI Guard를 개발했다. 정상적인 AI 활용을 유지하면서 잠재적 위험을 줄이는 것이 나의 목표다.

이 저장소에는 MIT Maker Portfolio 심사용으로 구성한 현재 핵심 엔진의 Source Code Snapshot과 초기 개발 자료를 제공한다. 초기 시제품은 설계 문서, 모델 학습 코드와 데이터 샘플, 구현 화면 및 평가 요약을 중심으로 소개한다.

## 1. 프로젝트 개요 (Project Overview)

2024년 Round Square 국제교류 프로그램에서 해외 친구들과 AI 챗봇에 농담을 요청했다가 인종을 비하하는 듯한 응답을 접했다. 이 경험을 통해 AI의 잘못된 답변이 실제 사람과 관계에 영향을 미칠 수 있다는 문제를 발견했다.

이 문제를 해결하기 위해 2024년부터 입력과 출력을 검사하는 Bidirectional Guardrail 구조를 구상했다. GPT-4o mini 기반 Prompt Engineering으로 초기 시제품을 구현하고, LoRA Fine-tuning을 통해 별도로 위험 분류 모델을 실험했다. 2025년 5월 초기 시제품을 완성했다. 이후 실제 기업 환경의 요구사항을 반영하여 망 분리 운영, 탐지 정확도, 처리 속도 및 비용을 고려한 현재의 핵심 엔진으로 발전시켰다.

아이디어 구상부터 발명, 특허, 외부 전문가 피드백, 상용화까지의 전체 프로젝트 진행 과정은 [DEVELOPMENT-LOG.md](docs/00.%20project-reference/DEVELOPMENT-LOG.md)에 정리했다.

## 2. 권장 검토 동선 (Recommended Review Path)

프로젝트 개요를 확인한 뒤에는 **Working Demo를 먼저 보는 것을 권장한다.** 실제 작동 모습을 확인한 후 관심 있는 기술 및 개발 과정의 자료를 선택하여 살펴볼 수 있다.

![Recommended Review Path](images/review-path.svg)

1. **[Working Demo](#working-demo)** — 실제 엔진의 작동 및 검사 결과를 확인할 수 있는 데모 영상.
2. **Current System** — [ARCHITECTURE.md](docs/03.%20current-system/ARCHITECTURE.md)는 최종 엔진의 기술 구조, [ai-guard-pro](ai-guard-pro/)는 핵심 구현 코드, [EVALUATION.md](docs/03.%20current-system/EVALUATION.md)는 성능 평가를 설명한다.
3. **Engineering Process** — 초기 설계·구현과 핵심 엔진의 기술적 개선 과정을 확인할 수 있다.
    - **Early Development:** [Original Architecture](docs/01.%20early-development/01.%20architecture/ORIGINAL-ARCHITECTURE.md), [Fine-tuning](docs/01.%20early-development/02.%20fine-tuning/FINE-TUNING.md) 및 [Dataset Description](docs/01.%20early-development/04.%20datasets/dataset-description.md), [Prototype Implementation](docs/01.%20early-development/03.%20implementation/PROTOTYPE-IMPLEMENTATION.md)
    - **Engine Evolution:** [ENGINE-EVOLUTION.md](docs/02.%20engine-evolution/ENGINE-EVOLUTION.md) — 초기 시제품에서 최종 상용 엔진으로 발전하는 과정에서 직면한 기술적 문제, 검토한 대안, 주요 설계 결정 및 Trade-off를 설명한다. 주요 설계 변경 사례와 회귀 테스트 결과는 [Engineering Change Records (PDF)](docs/02.%20engine-evolution/engineering-change-records.pdf)에서 확인할 수 있다.
4. **Supporting Evidence** — [특허, 전문가 피드백, 발명대회 및 상용화 증빙](docs/04.%20supporting-evidence/)

## 3. 핵심 기능 및 기술적 차별성 (Key Features & Technical Differentiators)

AI Guard의 핵심 설계는 서로 다른 탐지 기술을 위험의 특성에 따라 결합하고, 기업별 정책과 실제 운영 환경의 제약을 반영하여 탐지 성능, 처리 속도 및 비용의 균형을 맞추는 것이다. 초기 상용 엔진의 5단계 검사 구조를 3단계로 재설계하고 문맥 분석과 데이터 보호 기능을 결합하여 위험을 탐지하면서 정상적인 AI 활용을 유지하고자 했다.

- **Adaptive Multi-stage Inspection:** Rule-based Filtering으로 명확한 정책 위반을 탐지하고, Semantic Similarity로 기존 위험 패턴과 의미가 유사한 질의를 검색한다. 앞 단계에서 차단되지 않은 질의는 LLM Classification으로 추가 분석하여 탐지 범위를 보완하고 불필요한 후속 위험 검사를 줄인다.
- **Context-aware Detection:** 최종 AI 분류 전에 현재 질의와 이전 대화 맥락을 활용하여 모호하거나 간접적으로 표현된 요청의 의미를 재구성한다. 단일 문장만으로 판단하기 어려운 위험을 분석하는 데 활용한다.
- **Organization-specific Policy:** 고객사별 규칙, 위험 유형별 판단 기준 및 대응 정책을 적용한다. 검사 결과와 운영 기록은 오탐·미탐 분석 및 정책 개선에 활용할 수 있다.
- **Enterprise Data Protection:** 질의와 첨부파일의 기업 기밀 관련 위험을 고객사별 정책에 따라 검사한다. 개인정보 탐지·마스킹과 설정된 규칙에 따른 입력 마스킹을 지원하여 민감정보의 노출을 줄이고 정상적인 문서 활용을 돕는다.
- **Reliable Decision Handling:** ATTACK, BENIGN, ERROR를 구분하여 확인된 정책 위반, 정상 판정 및 인식된 검사 실패를 별도로 처리한다.
- **On-premises Deployment:** 내부 Embedding 및 LLM 서버를 활용하여 외부 AI API 의존도를 낮추고 망 분리 환경의 운영을 지원한다.

단계별 처리 흐름, 모델 구성, Database 및 API의 상세 설계는 [ARCHITECTURE.md](docs/03.%20current-system/ARCHITECTURE.md)에서, 기술적 대안을 비교하고 검사 구조를 개선한 과정은 [ENGINE-EVOLUTION.md](docs/02.%20engine-evolution/ENGINE-EVOLUTION.md)에서 설명한다.

## 4. 핵심 소스코드 (Core Source Code)

현재 내가 설계·구현한 핵심 엔진은 [ai-guard-pro](ai-guard-pro/)에 있다. 다음 파일은 소스코드를 검토하기 위한 주요 진입점이다.

| Source Code | Responsibility |
| --- | --- |
| [guardrail_service.py](ai-guard-pro/app/services/guardrail_service.py) | 전체 검사 제어 |
| [guardrail_stages.py](ai-guard-pro/app/services/guardrail_stages.py) | 단계별 검사 및 질의 재작성 |
| [guardrail_result.py](ai-guard-pro/app/services/guardrail_result.py) | 판정 결과 처리 |
| [file_scan.py](ai-guard-pro/app/routers/file_scan.py) | 첨부파일 및 출력 DLP 검사 API |

기능별 세부 구현 파일은 Architecture 문서의 각 기술 설명에 연결되어 있다.

## 5. 개발 범위 및 협업 (My Contributions)

- **Initial Prototype:** 아이디어 구상, 시스템 설계, 데이터 구축, 모델 실험, 사용자·관리자 화면 구현 및 자체 평가를 직접 담당했다.
- **Commercial Core Engine:** 핵심 엔진인 `ai-guard-pro`의 설계·구현 및 연동 API를 담당했다. 전략적 제휴를 맺은 보안 전문기업 In the Forest는 고객사의 요구사항을 전달하고 상용 사용자·관리자 애플리케이션 및 해당 애플리케이션의 Database를 구현했다. 데모의 상용 서비스 화면은 이 협업 결과의 일부이다.

최종 엔진 개발 과정에서 Claude를 Debugging, Refactoring 및 Performance Optimization에 활용했으며 변경 사항을 직접 검토·수정했다. 개인 및 협력자의 상세 기여도는 [CONTRIBUTIONS.md](docs/00.%20project-reference/CONTRIBUTIONS.md), 외부 기술과 개발 도구의 출처는 [SOURCES.md](docs/00.%20project-reference/SOURCES.md)에 정리했다.

## 6. 실행 환경 (Runtime Environment)

핵심 엔진은 FastAPI 기반의 서비스이다. 완전한 실행에는 PostgreSQL/pgvector, 적절한 GPU 자원, Model-serving Endpoint 및 검토용 정책 데이터가 필요하다.

- [main.py](ai-guard-pro/main.py)
- [requirements.txt](ai-guard-pro/requirements.txt)
- [Dockerfile](ai-guard-pro/Dockerfile)
- [init.sql](ai-guard-pro/init.sql)

### Working Demo

전체 서비스를 별도로 설치하지 않고도 데모 영상을 통해 AI Guard의 실제 작동과 검사 결과를 확인할 수 있다. 동일한 영상은 MIT Maker Portfolio의 SlideRoom에도 별도로 제출한다.

**[Watch AI Guard Demo](demo/ai%20guard%20demo.mp4)**

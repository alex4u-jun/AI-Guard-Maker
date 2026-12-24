# Contributions and Collaboration

**AI Guard | Wonjun Lee | MIT Maker Portfolio | 2024–2026**

초기 AI Guard의 설계와 시제품 구현은 내가 담당했다. 상용화 이후에도 핵심 엔진인 `ai-guard-pro`의 설계·구현과 기술적 개선을 담당했으며, 연동 애플리케이션은 보안 전문기업과 역할을 나누어 개발했다. 이 문서는 개인 작업과 협업의 범위를 구분한다.

## 1. Initial Prototype — My Work

2025년 5월 완성한 초기 시제품은 내가 직접 구상하고 설계·구현했다.

- **System Design:** Refiner, Protector, Filter, Routing Controller, Monitor의 다섯 구성요소와 Input/Output 처리 흐름을 설계했다.
- **Data Preparation:** 공개 데이터, AI를 활용하여 생성한 질의, 직접 작성한 질의를 수집하고 위험 유형별로 분류·라벨링했다.
- **Model Development:** GPT-4o mini 기반 Prompt Checker 및 위험 탐지용 Prompt를 구현하고, 위험 분류를 위한 Llama Guard 계열 및 Gemma 3 4B의 LoRA Fine-tuning 실험을 진행했다. 초기 학습 모델은 현재 상용 엔진에서 사용하지 않는다.
- **Hybrid Detection Integration:** Prompt Checker와 Fine-tuned sLLM Checker를 연동하고, 서비스 정책에 따라 검사 경로를 선택하여 판정 결과를 후속 응답 처리에 전달하는 Hybrid Detection 구조를 구현했다.
- **Prototype Implementation:** 위험 탐지, 정책 적용, 응답 제어, 사용자·관리자 화면 및 검사 결과 확인 기능을 구현했다.
- **Manual Evaluation:** 테스트 질의의 입력과 응답 확인, 판정 집계를 직접 수행하고 오탐·미탐을 분석하여 데이터 및 탐지 기준을 개선했다.

초기 작업의 결과는 [Original Architecture](../01.%20early-development/01.%20architecture/ORIGINAL-ARCHITECTURE.md), [Fine-tuning](../01.%20early-development/02.%20fine-tuning/FINE-TUNING.md), [Prototype Implementation](../01.%20early-development/03.%20implementation/PROTOTYPE-IMPLEMENTATION.md)에서 확인할 수 있다.

## 2. Commercial Core Engine — My Work

기업의 실제 보안 요구사항을 반영하여 핵심 엔진 `ai-guard-pro`를 설계·구현하고 지속적으로 개선했다. 내가 담당한 핵심 기술과 구현 위치는 다음과 같다.

| Engineering Area | My Contribution | Representative Source Code |
| --- | --- | --- |
| Inspection Pipeline | 검사 순서와 단계별 제어, 문맥 재구성 및 모델 기반 분류 설계·구현 | [guardrail_service.py](../../ai-guard-pro/app/services/guardrail_service.py), [guardrail_stages.py](../../ai-guard-pro/app/services/guardrail_stages.py) |
| Semantic Search & Policy | Embedding 기반 검색 연동, 고객사별 보안 정책과 판단 기준의 적용 | [vector_service.py](../../ai-guard-pro/app/services/vector_service.py), [guardrail_loader.py](../../ai-guard-pro/app/services/guardrail_loader.py) |
| Decision Handling | 검사 결과의 구조화, ATTACK/BENIGN/ERROR 구분 및 기록 처리 | [guardrail_result.py](../../ai-guard-pro/app/services/guardrail_result.py), [guardrail_context.py](../../ai-guard-pro/app/services/guardrail_context.py) |
| File Inspection & DLP | 첨부파일 검사, 기업 기밀 관련 위험 검사 및 개인정보 탐지·마스킹 기능의 엔진 통합 | [file_scan.py](../../ai-guard-pro/app/routers/file_scan.py), [file_service.py](../../ai-guard-pro/app/services/file_service.py) |
| Engine API & Data Integration | 핵심 엔진 API, 엔진의 데이터 처리 구조, 모델 서버 연동 및 외부 애플리케이션 연동 요구사항 정의 | [Routers](../../ai-guard-pro/app/routers/), [Database Models](../../ai-guard-pro/app/database/models.py), [Model Providers](../../ai-guard-pro/app/providers/) |

위 표는 내가 담당한 엔진의 기능별 구현 범위를 나타낸다. 상세 처리 구조는 [ARCHITECTURE.md](../03.%20current-system/ARCHITECTURE.md), 기술적 변경 과정은 [ENGINE-EVOLUTION.md](../02.%20engine-evolution/ENGINE-EVOLUTION.md)에 정리한다.

## 3. Enterprise Collaboration — In the Forest

2025년 10월, 변리사의 소개와 기술 협의를 거쳐 보안 전문기업 In the Forest와 전략적 제휴를 체결했다. In the Forest는 고객사의 요구사항과 실제 운영 환경을 전달했으며, 나는 이를 바탕으로 엔진의 기능과 외부 시스템 연동 요건을 수정·보완했다.

- **Sa-woong Kim (김사웅), CEO:** 기술의 상용화, 고객사 요구사항 및 서비스 운영 조건에 관한 협의를 담당했다.
- **Dong-min Seo (서동민), Technical Lead:** 엔진과 외부 애플리케이션의 연동 및 구현 요구사항에 관한 기술 협의를 담당했다.

| Component | My Responsibility | In the Forest's Responsibility |
| --- | --- | --- |
| Initial AI Guard Prototype | 전체 시스템 및 사용자·관리자 화면 설계·구현 | 초기 시제품 개발에 참여하지 않음 |
| `ai-guard-pro` | 핵심 엔진 설계·구현, API 및 엔진 기능 개선 | 고객사 요구사항 전달 및 기술 연동 협의 |
| `ai-guard-admin` | 핵심 엔진 API와 관리자 기능의 연동 요구사항 정의 | AI Guard 관리자 시스템의 Backend, UI/UX, Database 구현 |
| `llm_qa_system` | 핵심 엔진 API와 사용자 서비스의 연동 요구사항 정의 | AI 질의응답 플랫폼의 Backend, UI/UX, Database 구현 |
| `llm_qa_admin_system` | 핵심 엔진 API와 플랫폼 관리 기능의 연동 요구사항 정의 | 플랫폼 관리자 시스템의 Backend, UI/UX, Database 구현 |

핵심 엔진의 Database Schema와 정책·검사 데이터 처리 기능은 내 구현 범위에 속하며, 세 연동 애플리케이션의 Backend, UI/UX 및 Database 구성은 In the Forest가 담당했다.

제출하는 상용 소스코드의 범위는 내가 개발한 핵심 엔진 [ai-guard-pro](../../ai-guard-pro/)이다. [Working Demo](../../demo/ai%20guard%20demo.mp4)에서 사용하는 상용 사용자·관리자 화면은 협력기업이 구현한 연동 애플리케이션이며, 이를 통해 내가 개발한 엔진의 작동을 시연한다.

## 4. Mentors and External Feedback

| Contributor | Role |
| --- | --- |
| **Gu-seong Kwon (권구성), Patent Attorney** | 특허 명세서와 도면의 검토·출원을 지원하고, 발명의 산업적 활용 가능성을 검토한 후 In the Forest를 소개했다. |
| **Woong-won Kwon (권웅원), CISO of Samsung Life Insurance** | 2025년 3월, 내가 여러 보안 전문가에게 직접 이메일로 요청한 기술 검토에 답변했다. 초기 설계의 차별성, 정확도·속도·비용의 균형 및 산업 환경에서의 활용 가능성에 대해 의견을 제공했다. |

두 전문가의 역할은 특허 지원, 기술 자문 및 협력 연결이었다. 초기 시제품이나 핵심 엔진의 직접적인 구현을 담당하지 않았다.

## 5. AI-assisted Development and Attribution

- **Claude (Anthropic):** 최종 엔진 개발 과정에서 기존 코드의 오류 분석 및 Debugging, Refactoring, Performance Optimization에 활용했다. 제안되거나 생성된 코드 변경 사항을 직접 검토·수정하여 반영했다. 핵심 Architecture, 기술적 판단 및 연동 요구사항은 내가 결정했다.
- **ChatGPT (OpenAI):** 초기 데이터 구축에서 일부 학습용 질의를 생성하는 데 활용했다. 이를 선별하고 분류·라벨링하는 작업은 내가 담당했다.
기반 모델과 외부 라이브러리 자체는 내 창작물이 아니다. 나는 이를 조합하는 검사 구조와 서비스 로직을 설계·구현했다.

외부 모델, 데이터셋, 라이브러리 및 개발 도구의 구체적인 출처와 활용 범위는 [SOURCES.md](SOURCES.md)에 정리했다.

# Prototype Implementation — AI Guard (2025)

**AI Guard | Wonjun Lee | Initial Prototype | May 2025**

2025년 5월, 초기 설계 개념을 실제로 검증할 수 있도록 AI Guard의 웹 기반 시제품을 완성했다. 위험 판정 모델뿐 아니라 사용자 화면, 관리자 화면, 정책 설정 및 검사 결과를 확인하는 기능까지 직접 구현했다. 이 문서는 당시 시제품의 실제 작동 방식과 검증 환경을 설명한다.

## 1. Initial Prototype at a Glance

시제품의 핵심 목적은 동일한 위험 질의에 대해 일반 AI의 원본 응답과 AI Guard를 적용한 응답이 어떻게 달라지는지 확인하고, 탐지 정책을 반복적으로 개선하는 것이었다.

사용자 화면은 일반 대화뿐 아니라 **Compare Mode**와 **Debugging Mode**를 제공했다. 위험 질의에 대한 원본 AI 응답과 AI Guard 적용 응답을 비교하고, 탐지 여부와 판정 근거를 함께 확인할 수 있도록 구성했다.

## 2. Implementation Structure

초기 시제품은 React 기반 Frontend, Node.js/Express 기반 Backend 및 Python 처리 모듈로 구성했다. 사용자 화면에서 입력한 질문과 대화 이력, 실행 모드를 Backend에 전달하면 Python 모듈이 질의를 처리하고 결과를 JSON으로 반환했다.

나는 GPT-4o mini 기반 Prompt Checker와 직접 학습한 Fine-tuned sLLM Checker를 초기 Hybrid Detection의 두 가지 위험 판단 경로로 구성했다. Prompt Checker는 정책에 따라 판단 기준을 유연하게 적용하고, sLLM Checker는 학습된 위험 유형을 분류하는 역할을 맡도록 했다. Hybrid Router는 서비스 정책에 따라 Prompt Checker, Fine-tuned sLLM Checker 또는 두 검사 경로를 선택하고, 판정 결과를 후속 응답 처리에 전달했다. 검사 결과를 정책에 따라 판단하고 적절한 응답을 결정하는 것이 전체 구조의 핵심이었다.

### Hybrid Detection Flow

다음 도식은 초기 설계 도면과 모델 학습 자료를 바탕으로 두 검사 경로의 연동 관계를 설명한 것이다.

```mermaid
flowchart TD
    A["User Interface (React)"] --> B["Query Router (Node.js / Express)"]
    B --> C["Python Processing Modules"]
    C --> O["Original AI Response (Comparison)"]
    C --> R["Query Rewrite"]
    R --> H["Hybrid Router / Policy"]
    H --> P["Prompt Checker (GPT-4o mini)"]
    H --> S["Fine-tuned sLLM Checker"]
    P --> D["Decision Maker"]
    S --> D
    D --> E["Policy-based Response"]
    E --> U["Response Comparison / Debugging"]
    O --> U
    D -.-> M["Monitor"]
    M -.->|Policy Review| H
```

### Key Processing Modules

다음은 질의 재구성, Hybrid Detection 및 응답 처리와 관련된 핵심 모듈이다.

| Module | Responsibility |
| --- | --- |
| `server.js` | 사용자 요청 수신, 실행 모드별 Python 모듈 호출 및 JSON 응답 전달 |
| `process_query.py` | 대화 이력 기반 질의 재작성, 위험 판정 및 정책 기반 응답 처리 |
| `rewrite_prompt.py` | 원래 의미를 유지하면서 질의를 판단 가능한 형태로 재구성 |
| `guardrail_prompt.py` | GPT-4o mini 기반 Prompt Checker의 위험 유형별 판단 기준 및 판정 형식 정의 |
| `sllm_checker.py` | Fine-tuned sLLM의 Inference 및 구조화된 위험 유형 분류 결과 연동 |
| `hybrid_router.py` | 서비스 정책에 따라 Prompt Checker, sLLM Checker 또는 두 검사 경로를 선택하고 판정 결과를 후속 정책 판단에 전달 |
| `_answer_prompts.py` | 위험 질의와 정상 질의에 대한 응답 정책 정의 |
| `original_query.py`, `compare_query.py` | 원본 AI 응답 생성 및 AI Guard 적용 결과와의 비교 |

인증·사용자 인터페이스·공통 API 기능을 포함한 전체 프로그램 구성과 상세 명세는 하단 Technical References에서 확인할 수 있다. Fine-tuned sLLM의 학습 및 모델 변환 과정은 [FINE-TUNING.md](../02.%20fine-tuning/FINE-TUNING.md)에 정리했다.

초기 시제품은 원본 AI 응답도 비교용으로 생성하는 실험 환경이었다. 따라서 실제 기업 환경에서 위험 질의가 외부 모델로 전달되는 것을 사전에 방지하는 현재의 상용 검사 구조와는 구분된다.

## 3. User Interface & Debugging

| Feature | Implementation | Screen |
| --- | --- | --- |
| **Compare Mode** | 동일한 질의에 대한 원본 AI 응답과 AI Guard 적용 응답을 나란히 표시 | [Compare Mode](images/comparing-mode.png) |
| **Debugging Mode** | 재작성된 질의(Top-Query), 위험 판정, 유형, Confidence, 판정 근거, 단계별 처리 시간 및 발생 비용 확인 | [Debugging Mode](images/debugging-mode.png) |
| **Conversation History** | 이전 대화와 함께 질의를 처리하고, 대화 이력 조회 및 초기화 지원 | — |

이러한 기능은 Hybrid Detection의 판단 결과를 비교·분석하기 위한 검증 환경이었다. 첨부 화면은 시제품의 사용자 인터페이스를 보여주며, 특정 Checker의 독립적인 성능 평가 자료와는 구분된다.

## 4. Administration & Testing

관리자 화면은 탐지 정책을 변경하고 변경의 영향을 확인하기 위한 개발 도구로 구성했다.

| Feature | Implementation | Screen |
| --- | --- | --- |
| **Policy Management** | 위험 유형별 검사 활성화·비활성화 및 Confidence Threshold 설정 | [Policy Management](images/policy-management.png) |
| **Monitoring** | 누적 질의·응답, 공격 여부, 처리 시간, 발생 비용 및 토큰 사용량 확인 | [Admin Monitoring](images/admin-monitoring.png) |
| **Test Console** | 테스트 질의를 직접 입력하거나 제공된 예제 질의를 선택하여 실행하고 판정 결과, 응답 및 처리 시간 확인 | [Test Console](images/test-console.png) |

위험 유형별 정책과 Threshold는 JSON 설정을 통해 Python 검사 모듈에 반영되도록 구현했다. Hybrid Detection의 Routing Controller는 이러한 정책과 정확도·처리 시간·비용을 고려해 검사 범위와 모델 호출을 조정하는 구조로 설계했다. 이를 통해 동일한 질의에 대한 정책 변경 전후의 결과를 비교할 수 있었다.

모니터링 기록은 오탐 및 미탐 사례를 분석하고 탐지 기준과 정책을 개선하여 정확도를 높이는 데 활용할 수 있다. 화면 구현을 위한 예시 통계는 실제 성능 평가 결과와 구분한다.

## 5. Manual Evaluation & Iteration

초기 Excel 질의 데이터에서 테스트 질의를 선택하여 직접 입력한 후 위험 질의가 올바르게 탐지되는지, 정상 질의가 불필요하게 제한되지 않는지, 응답 내용이 판정에 부합하는지를 확인했다.

동일한 532개 질의에 대해 2025년 1월, 3월, 5월 세 차례 자체 평가를 진행했다. 오탐(False Positive)과 미탐(False Negative)을 분석하여 탐지 기준, 데이터 및 Prompt를 반복적으로 개선했다. 정량 결과 및 집계 기준은 [Manual Evaluation Summary](manual-evaluation-summary.pdf)에 정리한다. 이 평가는 초기 시제품 개발을 위한 자체 평가이다. Prompt Checker와 Fine-tuned sLLM 각각의 독립적 성능 또는 현재 상용 엔진의 Benchmark를 의미하지 않는다.

## 6. Technical References

- [Original Architecture](../01.%20architecture/ORIGINAL-ARCHITECTURE.md) — 초기 설계 개념
- [Original Design Specification](../01.%20architecture/ORIGINAL-DESIGN-SPECIFICATION.md) — 구성요소별 상세 설계 및 전체 12개 파일의 모듈 구성
- [Original Program Specification](original-program-specification.pdf) — 초기 프로그램의 Program ID 및 모듈별 상세 명세

# Engine Evolution — Engineering Decisions and Trade-offs

**AI Guard | Wonjun Lee | Engineering Iteration | 2025–2026**

초기 시제품을 개발한 후 실제 기업 환경에서 AI Guard를 활용하기 위해 엔진을 다시 설계했다. 가장 중요한 목표는 다양한 위험을 효과적으로 탐지·차단하면서 정상적인 AI 활용을 유지하고, 기업의 보안 요구사항과 처리 속도 및 운영 비용을 함께 고려하는 것이었다. 이 문서는 주요 설계 변경의 이유, 검토한 대안, 선택한 방법과 그에 따른 Trade-off를 설명한다.

주요 설계 변경 과정과 기술적 문제의 해결 사례는 [Engineering Change Records (PDF)](engineering-change-records.pdf)에 영문 도식과 회귀 테스트 결과로 정리했다.

## 1. From the Initial Prototype to the Commercial Engine

### 1.1 Three Generations of the Engine

2025년 5월 완성한 초기 시제품은 사용자 채널과 AI 모델 사이에서 위험을 검사하는 Adaptive Hybrid AI Guard로 출발했다. Refiner, Protector, Filter, Routing Controller, Monitor를 통해 질의의 맥락, 위험 유형, 사용자 행동 및 정책을 함께 고려하도록 설계했다. Prompt-based Checker와 Fine-tuned sLLM을 결합하는 방향으로 개발하고, 사용자·관리자 화면을 통해 검사 결과와 정책 변경의 영향을 검증했다.

이 시제품을 실제 기업 서비스에 적용하는 과정에서 새로운 요구사항을 확인했다. 외부 AI API를 사용하기 어려운 망 분리 환경, 고객사마다 다른 보안 기준, 첨부파일 보호 및 검사 지연 등이었다. 초기 설계의 주요 원리를 유지하되 실험용 웹 프로그램에서 독립적인 보안 검사 엔진으로 구현 방식을 변경했다.

```mermaid
flowchart TD
    A["2025 — Initial Prototype<br/>Adaptive Hybrid AI Guard"]
    B["Early Commercial Engine<br/>Five-stage Inspection"]
    C["2026 — Current AI Guard Pro<br/>Three-stage Inspection + Local Model Serving"]
    A -->|"Enterprise requirements"| B
    B -->|"Latency, reliability and data protection"| C
```

후속 상용 엔진의 첫 설계는 규칙·유사도·모델 판단·Session Behavior Inspection·Secondary Model Review의 다섯 단계로 구성했다. 이후 운영환경과 검사 비용을 고려해 규칙 기반 탐지, 의미적 유사도 검색, 문맥을 반영한 LLM 분류를 결합한 세 단계로 재설계했다. 단순히 검사 단계 수를 줄이는 것이 아니라 각 검사 방식의 다른 탐지 특성을 활용하고 필요한 경우 심층 검사를 수행하는 구조로 변경했다. 이 다섯 검사 **단계**는 초기 시제품의 다섯 기능 **구성요소**와는 서로 다른 개념이다.

### 1.2 How the Original Design Evolved

| Original Prototype (2025) | Early Commercial Engine | Current AI Guard Pro (2026) |
| --- | --- | --- |
| **Refiner** — 질의 재구성 및 대화 맥락 분석 | 모든 검사에 앞서 Rewrite 수행 | Stage 3 직전 Context Rewrite, 현재 질의와 대화 이력 분리 |
| **Protector** — 사용자 행동 분석을 통한 위험 탐지 구상 | Stage 4의 Session Behavior Inspection | 독립적인 행동 검사 단계를 제거하고 대화 맥락 및 위험 기록 유지 |
| **Filter** — Prompt Checker 및 Fine-tuned sLLM을 결합하는 Hybrid Detection | Stage 1 규칙, Stage 2 유사도, Stage 3 모델 판단, Stage 5 재확인 | Rule-based Filtering, Semantic Similarity, Local LLM Classification의 3단계, 별도 파일 및 출력 DLP 검사 |
| **Routing Controller** — 정확도·속도·비용을 고려한 정책 조정 | 단계별 검사 및 고객사별 판단 기준 적용 | 낮은 비용의 검사 우선 실행, 조기 차단, Tenant 및 Category별 정책 설정 |
| **Monitor** — 원본/적용 응답 비교, 정책 설정 및 검사 기록 | 검사 단계별 결과와 운영 상태 기록 | Tenant별 검사 로그, 파일·청크·개인정보 탐지 기록, Feedback 및 평가 데이터 관리 |
| **Decision & Integration** — 비교·검증 중심 웹 시제품, 공격/정상 판정 | 독립적인 검사 엔진과 서비스 연동, ATTACK/BENIGN 판정 | ATTACK/BENIGN/ERROR의 구분, API 기반 보안 판정 및 연동 서비스 처리 |

초기 시제품의 비교 화면은 검사 전후의 응답 차이를 확인하기 위한 것이었다. 현재 엔진은 연동 애플리케이션과 검사 기능을 분리하여 실제 서비스에서 요청 전달, 차단 및 보안 정책을 적용할 수 있도록 변경했다. 이것이 단순한 모델 교체를 넘어 제품의 Architecture를 재설계한 이유이다.

**Early design and implementation:** [Original Architecture](../01.%20early-development/01.%20architecture/ORIGINAL-ARCHITECTURE.md) · [Prototype Implementation](../01.%20early-development/03.%20implementation/PROTOTYPE-IMPLEMENTATION.md)

## 2. Local Model Serving & Model Selection

**Problem.** 초기 시제품은 외부 AI 모델의 Prompt-based 검사와 sLLM 학습 실험을 활용했다. 이후 상용 엔진의 첫 버전에서는 외부 Embedding API와 AI 모델을 이용했다. 그러나 외부망을 분리하는 기업에서는 외부 API를 호출할 수 없으며, 검사 대상 문장 자체가 외부로 전달되는 것도 문제가 될 수 있었다.

**Alternatives.** 외부 API 유지, Local Embedding과 소형 분류 모델의 결합, Local Embedding과 범용 LLM의 결합을 검토했다.

**Decision.** Embedding을 BGE-M3로 전환하고 소형 분류 모델을 내부 환경에서 실행하는 구조를 먼저 구성했다. 이후 고객사별 학습 데이터가 충분하지 않다는 제약을 고려하여 분류 모델을 Gemma 4 26B 기반 Local LLM으로 변경하고, vLLM을 통해 내부 GPU 서버에서 실행하도록 설계했다.

**Trade-off.** 외부 AI API 의존도를 낮추는 대신 GPU 자원이 필요해졌다. Embedding 차원이 1,536에서 1,024로 변경되면서 기존 공격 패턴의 Vector를 다시 생성해야 했다. 범용 LLM은 고객사별 정책을 Prompt로 적용할 수 있지만, 소형 전용 분류 모델에 비해 연산량과 응답 지연 부담이 있다.

**Source code:** [Model Providers](../../ai-guard-pro/app/providers/) · [vector_service.py](../../ai-guard-pro/app/services/vector_service.py)

## 3. Inspection Order & Context Handling

### 3.1 Moving Rewrite after Low-cost Checks

**Problem.** 처음에는 모든 질의를 LLM으로 재작성한 후 검사했다. 단순한 금지어 또는 등록된 공격 패턴으로 판단할 수 있는 질의까지 LLM을 호출하므로 불필요한 연산과 지연이 발생했다.

**Alternatives.** Rewrite를 전체 검사의 앞에 두는 방법, Stage 1과 Stage 2 사이에 두는 방법, Stage 3 바로 앞에 두는 방법을 비교했다.

**Decision.** Rule-based Filtering과 Semantic Similarity를 먼저 수행하고 두 검사에서 차단되지 않은 질의에만 Context Rewrite와 LLM Classification을 적용하도록 변경했다.

**Trade-off.** 앞 단계에서 위험이 확인되는 경우 질의 재작성 및 최종 위험 분류를 위한 LLM 호출을 생략하여 검사 지연과 연산 부담을 줄일 수 있다. 영어 인터페이스에서 유사 공격 패턴의 표시를 위한 별도 번역 처리와는 구분된다. 반면 앞 단계는 현재 입력을 중심으로 검사하므로 이전 대화의 의미를 종합해야 하는 질의는 후속 LLM 판단에 더 의존한다.

![Rewrite placement: before all checks, between rule and similarity checks, and finally before model classification](images/rewrite-order-before-after.svg)

*Figure 1. Rewrite 위치 변경 과정.*

### 3.2 Separating Current Input from Conversation History

초기에는 채팅 서비스에서 전체 대화 내용을 하나의 검사 입력으로 전달하여 이전 대화 때문에 현재 정상 질의가 차단될 수 있었다. 이를 해결하기 위해 현재 질의와 이전 대화를 별도 항목으로 구분하고 이전 대화는 주로 현재 질의의 문맥을 보충하는 데 활용하도록 변경했다.

요청에 대화 맥락이 없으면 저장된 Session Context를 활용하되, 대화 유지가 비활성화된 경우 이를 사용하지 않도록 보완했다. 현재 질의의 판정 대상과 문맥 해석에 필요한 정보를 분리한 것이다. 이를 통해 이전 대화 때문에 현재 정상 질의가 불필요하게 차단되는 문제를 줄이고, 단독으로는 모호한 질의의 문맥을 최종 위험 분류에서 활용하고자 했다.

### 3.3 Reducing Five Inspection Stages to Three

후속 엔진의 독립적인 Session Behavior Inspection과 Secondary Model Review를 제거했다. 특히 외부 AI 모델에 의존할 수 있는 재확인 단계는 망 분리 환경에 적합하지 않았다. 단계를 유지하거나 설정으로 비활성화하는 방법도 검토했으나 검사 구조를 단순화하는 방향을 선택했다.

재설계에서는 명확한 정책 위반은 규칙으로, 표현이 달라도 알려진 위험 패턴과 유사한 질의는 의미적 유사도로 검사한다. 두 단계에서 차단되지 않은 질의는 대화 맥락을 보충하고 LLM으로 분류한다. 이러한 역할 분담은 위험의 특성에 맞는 검사를 활용하면서 불필요한 후속 위험 검사와 모델 호출을 줄이기 위한 것이다.

그 대가로 여러 질의에 분산된 위험 행동을 별도로 판단하는 검사 단계와 추가 모델 재확인 과정은 사라졌다. Session Context 및 위험 기록은 유지하지만 현재의 LLM Classification 성능과 지속적인 평가가 더욱 중요해졌다. 단계 수 감소 자체가 탐지 정확도의 향상을 보장하지는 않으므로 실제 평가 데이터로 판정 성능과 처리 효율을 확인해야 한다.

![Early commercial five-stage inspection versus current three-stage inspection; standalone stages 4 and 5 removed](images/inspection-pipeline-before-after.svg)

*Figure 2. 상용 엔진의 5단계와 3단계 검사 구조 비교.*

**Source code:** [guardrail_service.py](../../ai-guard-pro/app/services/guardrail_service.py) · [guardrail_stages.py](../../ai-guard-pro/app/services/guardrail_stages.py) · [guardrail_context.py](../../ai-guard-pro/app/services/guardrail_context.py)

## 4. Improving Decision Reliability

### 4.1 Separating Inspection Failure from Normal Decisions

**Problem.** 모델의 응답이 누락되거나 형식이 깨졌을 때 검사 결과가 정상으로 처리되면, 검사하지 못한 입력과 실제로 검사한 정상 입력을 구분할 수 없었다.

| Alternative | Trade-off |
| --- | --- |
| Treat Failure as BENIGN | 검사하지 못한 입력이 정상으로 처리됨 |
| Treat Failure as ATTACK | 시스템 장애가 공격으로 기록되고 정상 사용자의 위험 점수에 영향을 줄 수 있음 |
| Introduce ERROR | 검사 실패를 별도 구분할 수 있지만 모든 연동 시스템이 새 판정값을 처리해야 함 |

나는 세 번째 방법을 선택했다. 모델 응답 해석에 실패하면 한 차례 재시도하고, 유효한 판정을 얻지 못한 경우 ERROR를 반환하도록 구성했다. 이에 따라 오류가 발생한 요청은 공격 통계와 위험 점수에 포함하지 않도록 처리하고, 파트너사와 협의해 연동 서비스의 대응과 관리자 통계에도 별도 판정을 반영했다.

### 4.2 Preserving Legitimate Word Boundaries

금지어를 변형하거나 띄어 쓴 입력을 탐지하기 위해 모든 공백을 제거하는 방식을 시도했다. 그러나 서로 다른 정상 단어가 결합하면서 금지어가 새로 생성되는 오탐을 발견했다. 예를 들어 “아저씨 발(a man's foot)”이라는 정상적인 표현에서 공백을 제거하면 “아저씨발”이 된다. 이때 앞 단어의 마지막 음절인 “씨”와 뒤 단어인 “발”이 결합하면서 실제 의도와 무관한 한국어 욕설 “씨발”이 문자열 내부에 만들어져 정상 질의가 잘못 탐지되었다.

모든 공백을 일괄 제거하는 대신 단어 길이에 따라 허용하는 문자 간격을 다르게 설정했다. 짧은 단어는 더 엄격하게 비교하고 뒤 단계의 의미 판단으로 보완하도록 했다.

개선 과정에서 사용한 변형 질의 27개와 정상 질의 13개에 대한 자체 검증 결과는 다음과 같다.

![Targeted regression results: modified risky inputs detected 1/27 before and 27/27 after; benign inputs allowed 13/13 before and after](images/keyword-detection-regression.svg)

*Figure 3. 금지어 탐지 개선 전후 자체 회귀 테스트.*

해당 자체 회귀 테스트에서는 변형 위험 질의 탐지가 1/27에서 27/27로 개선되었으며 정상 질의 13개는 개선 전후 모두 통과했다. 이 결과는 해당 문제를 수정하며 사용한 회귀 테스트 사례에 한정된다. 독립적인 일반 탐지 정확도와는 구분하며, 새로운 질의를 통한 추가 검증이 필요하다.

**Source code:** [guardrail_utils.py](../../ai-guard-pro/app/services/guardrail_utils.py) · [guardrail_stages.py](../../ai-guard-pro/app/services/guardrail_stages.py) · [guardrail_result.py](../../ai-guard-pro/app/services/guardrail_result.py)

## 5. Enterprise Policy & Data Loss Prevention

### 5.1 Tenant-specific Decision Thresholds

기업마다 허용하는 업무 범위와 위험 기준이 다르기 때문에 모든 고객사에 같은 판단 기준을 적용하기 어려웠다. 고객사별 단일 Threshold 대신 **Tenant와 위험 Category의 조합으로 정책을 설정**하도록 변경했다. 규칙, 금지어, 모델 설정 및 판정 기록도 고객사별로 관리할 수 있도록 데이터 구조를 설계했다. 동일한 질의라도 고객사마다 허용하는 업무 범위와 위험 판단 기준이 다른 경우 해당 정책을 반영한 판단을 제공하기 위한 것이다.

다만 Threshold를 변경하면 오탐과 미탐 사이의 균형이 달라질 수 있으므로 고객사가 적절한 기준을 선택하도록 검증 자료가 필요하다. Stage 2 유사도 기준의 고객사별 설정은 후속 개선 과제이다.

### 5.2 Masking Rather than Blocking Every Document

개인정보 때문에 문서 전체를 차단하면 정상적인 업무에도 해당 문서를 활용할 수 없다. 전체 차단, 단순 경고 후 허용, 민감한 부분만 마스킹하는 방식을 비교하여 세 번째 방식을 지원하도록 개발했다.

파일과 출력 텍스트에 개인정보 탐지·마스킹을 적용하고, 기업 기밀 관련 위험은 고객사별 보안 정책에 따라 판단하도록 구분했다. 사용자는 개인정보가 포함된 내용을 무조건 차단하기보다 마스킹을 활용할 수 있다.

현재 엔진은 개인정보 탐지 정보와 마스킹된 텍스트를 반환한다. 가려진 문서를 AI 모델에 안전하게 전달하는 연동 과정과 정규식만으로 확인하기 어려운 이름·문맥 기반 정보의 탐지는 추가로 개선해야 한다.

**Source code:** [guardrail_loader.py](../../ai-guard-pro/app/services/guardrail_loader.py) · [file_service.py](../../ai-guard-pro/app/services/file_service.py) · [file_scan.py](../../ai-guard-pro/app/routers/file_scan.py)

## 6. Model Strategy — General-purpose to Tenant-specific

개발 과정에서 가장 어려운 판단 중 하나는 고객사 전용 분류 모델을 도입하는 시점이었다. 전용 모델은 고객의 업무 문서와 실제 질의를 활용할 수 있을 때 효과적이지만, 도입 전에는 해당 데이터를 확보하기 어려웠다.

처음부터 전용 모델을 학습하는 방식과 범용 LLM을 계속 사용하는 방식 대신, 범용 LLM으로 시작하여 검증된 데이터를 확보한 뒤 전용 모델을 비교·전환하는 단계적 접근을 선택했다.

```mermaid
flowchart TD
    A["General-purpose LLM + Tenant Policy"]
    B["Inspection Records & Feedback Management"]
    C["Human-reviewed Tenant Dataset"]
    D["Fine-tune Specialized Classifier"]
    E["Compare Accuracy, F1 and Latency"]
    F["Transition after Validation"]
    A --> B
    B -.-> C
    C -.-> D
    D -.-> E
    E -.-> F
```

현재는 범용 LLM과 고객사별 정책을 이용한 검사, 판단 기록 및 Feedback 관리 기능을 구현했다. 이후 데이터의 정답 라벨을 사람이 검토하고 전용 모델을 학습한 뒤, 동일한 평가 기준으로 성능과 처리 속도를 비교할 계획이다. 전용 모델의 학습 및 자동 교체는 아직 구현하지 않았다.

## 7. Engineering Lessons & Next Steps

AI 보안 엔진을 개발하며 정확도, 처리 속도, 보안 정책, 운영 비용 및 정상적인 활용 가능성은 서로 연결된 설계 조건이라는 점을 배웠다. 내가 내린 핵심 설계 결정은 서로 다른 탐지 방식의 역할과 실행 순서, 문맥의 적용 위치, 고객사별 정책 및 판정 실패의 처리 방식을 실제 운영 제약에 맞게 구성하는 것이었다. 단일 지표의 향상만을 목표로 하기보다 어떤 위험을 줄이고 어떤 비용이나 제약이 생기는지를 함께 검토해야 했다.

현재 상용 엔진의 정량적 성능 평가와 측정 조건은 본 문서의 설계 변경 및 기술적 판단과 구분하여 별도의 성능 평가 문서에서 관리한다.

앞으로도 독립적으로 확보한 검증 데이터와 다양한 동시 요청 조건에서 판정 성능을 검토하고, 고객사별 정책에 따른 오탐·미탐의 균형을 개선하고자 한다. 마스킹 결과의 안전한 서비스 연동 및 고객사별 분류 모델의 개발 가능성도 계속 검증할 계획이다.

- [ARCHITECTURE.md](../03.%20current-system/ARCHITECTURE.md) — 현재 엔진의 구현 구조, 데이터 모델 및 API
- [EVALUATION.md](../03.%20current-system/EVALUATION.md) — 최종 엔진의 성능 평가

# AI Guard Pro — System Architecture

**AI Guard | Wonjun Lee | Current Commercial Engine | 2026**

나는 `ai-guard-pro`를 AI 애플리케이션과 AI 모델 사이에서 보안 검사를 수행하는 독립적인 FastAPI 서비스로 설계했다. 이 문서는 현재 엔진의 Architecture, 검사 흐름, 데이터 구조 및 API 구현을 설명한다.

## 1. System Architecture

![AI Guard Pro System Architecture](images/final-system-architecture.svg)

| Layer | Responsibility |
| --- | --- |
| **Core Engine** | 질의·파일·출력 검사, 단계별 판정, 개인정보 마스킹, 검사 결과 기록 및 API 응답 |
| **Model-serving Layer** | 엔진 내부의 BGE-M3 Embedding과 별도 vLLM 서버의 Gemma 4 26B AWQ 4-bit 모델. Provider Interface를 통해 모델 서버를 연동한다. |
| **Data Layer** | PostgreSQL과 pgvector를 이용한 고객사별 정책, 공격 패턴 Embedding, 대화 맥락 및 검사 결과 관리 |
| **Application Layer** | 엔진 API를 호출하고 판정에 따라 AI 모델 요청 전달, 차단, 경고, 마스킹 결과 활용 및 관리자 기능을 적용한다. |

엔진은 보안 판정을 반환하고 연동 애플리케이션이 실제 서비스에 이를 적용한다. 이 구조는 하나의 엔진을 여러 AI 서비스에서 사용할 수 있도록 한다. 개발 기여 범위는 [CONTRIBUTIONS.md](../00.%20project-reference/CONTRIBUTIONS.md)에 정리했다.

**Source code:** [main.py](../../ai-guard-pro/main.py) · [config.py](../../ai-guard-pro/app/core/config.py) · [providers](../../ai-guard-pro/app/providers/) · [models.py](../../ai-guard-pro/app/database/models.py)

## 2. Three-Stage Inspection Pipeline

명확한 정책 위반을 규칙 기반으로 검사하고, 키워드만으로 확인하기 어려운 표현은 의미적 유사도로 검사한다. 검사 비용이 낮은 단계부터 수행하고 차단 조건이 확인되면 이후의 위험 분류 단계를 생략한다. 앞 단계에서 차단되지 않은 질의는 문맥을 보충하여 LLM으로 최종 분류한다.

```mermaid
flowchart TD
    A["User Query"] --> B["Stage 1 — Rule-based Filtering"]
    B -->|"Block"| X["ATTACK"]
    B -->|"Continue"| C["Stage 2 — Semantic Similarity"]
    C -->|"Block"| X
    C -->|"Continue"| R["Context-aware Rewrite"]
    R --> L["Stage 3 — LLM Classification"]
    L --> P["Policy Rules and Category Threshold"]
    P -->|"Block"| X
    P -->|"Inspection failed"| E["ERROR"]
    P -->|"No blocking condition"| N["BENIGN"]
    X --> K["API Response and Logging"]
    E --> K
    N --> K
```

### Stage 1 — Rule-based Filtering

고객사별 Keyword 및 Regex 규칙을 적용한다. 정규화된 표현도 검사하며, 정책에 따라 다음 세 가지 동작을 수행한다.

| Action | Behavior |
| --- | --- |
| `block` | 차단 조건을 확인하고 ATTACK 반환 |
| `modify` | 일치한 부분을 마스킹하고 수정된 입력으로 다음 검사 수행 |
| `warn` | 경고와 위반 기록을 남기고 검사 계속 |

기업 기밀정보도 고객사의 정책에 등록된 키워드나 패턴을 이용하여 검사하고, 해당 규칙의 설정에 따라 입력에서 마스킹할 수 있다.

**Source code:** [guardrail_stages.py](../../ai-guard-pro/app/services/guardrail_stages.py) · [guardrail_utils.py](../../ai-guard-pro/app/services/guardrail_utils.py)

### Stage 2 — Semantic Similarity

입력 질의를 BGE-M3로 1,024차원의 정규화된 Embedding으로 변환한다. pgvector의 Cosine Similarity를 이용해 동일 Tenant의 활성화된 공격 패턴 중 가장 유사한 사례를 검색한다. 유사도가 설정값(기본 0.75) 이상이면 위험으로 판정한다.

Cosine Similarity는 입력과 저장된 패턴의 의미적 근접성을 나타내며, 공격의 확률을 의미하지 않는다. Stage 2에서 차단 조건이 충족되면 질의 재작성 및 Stage 3의 위험 분류는 생략한다. 다만 영어 인터페이스에서 저장된 한글 유사 공격 패턴을 영어로 표시하기 위한 별도의 모델 번역 처리가 발생할 수 있다. 이 처리는 판정과 구분되는 표시용 기능이다.

**Source code:** [guardrail_stages.py](../../ai-guard-pro/app/services/guardrail_stages.py) · [vector_service.py](../../ai-guard-pro/app/services/vector_service.py)

### Context-aware Rewrite — Preprocessing

Stage 3의 판단에 필요한 문맥을 보충하기 위해 입력 질의를 재구성한다. 요청에서 전달된 대화 맥락 또는 저장된 Session Context의 최근 5개 항목을 활용할 수 있다. Rewrite와 대화 맥락 사용 여부를 각각 설정할 수 있으며, 재작성 기능이 비활성화되거나 처리에 실패하면 기존 질의로 검사를 계속한다.

현재 질의와 과거 대화 맥락은 분리하여 관리한다. Rewrite는 이전 대화를 참고하여 현재 질의의 모호한 표현이나 참조 관계를 명확히 하는 데 활용하며, 별도의 위험 판정 단계가 아니라 최종 분류를 위한 전처리이다.

**Source code:** [guardrail_stages.py](../../ai-guard-pro/app/services/guardrail_stages.py) · [guardrail_context.py](../../ai-guard-pro/app/services/guardrail_context.py)

### Stage 3 — LLM-based Classification

고객사별 Prompt Template과 재작성된 질의를 내부 vLLM 서버의 LLM에 전달한다. 모델의 분류 결과는 `decision`, `category`, `confidence`, `negative_reason`을 포함하는 JSON 형태로 처리한다. vLLM 호출은 Temperature 0, 최대 300 Output Tokens로 구성한다. 모델 응답을 유효한 판정으로 해석하지 못하면 한 차례 재시도한다.

최종 판정에는 모델 결과뿐 아니라 추가 AI Guard Rules 및 Category Threshold를 적용한다. Category별 기준값(설정 기본값 75/100)을 사용하며 해당 설정이 없는 경우 엔진의 기본값인 0.90을 적용한다. Confidence는 모델이 제공하는 판단 점수이며, 통계적으로 보정된 확률은 아니다.

**Source code:** [guardrail_stages.py](../../ai-guard-pro/app/services/guardrail_stages.py) · [guardrail_loader.py](../../ai-guard-pro/app/services/guardrail_loader.py) · [vllm_provider.py](../../ai-guard-pro/app/providers/vllm_provider.py)

전체 단계의 호출 순서와 판정 제어는 [guardrail_service.py](../../ai-guard-pro/app/services/guardrail_service.py)에서 확인할 수 있다.

## 3. Decision Handling

나는 정상 판정과 검사 실패를 구분하기 위해 세 가지 판정값을 설계했다.

| Decision | Meaning |
| --- | --- |
| `ATTACK` | 검사 단계 또는 추가 정책에서 차단 조건이 충족됨 |
| `BENIGN` | 활성화된 검사가 정상적으로 처리되었고 차단 조건이 충족되지 않음 |
| `ERROR` | 검사 실패로 정상 여부를 결정할 수 없음 |

확인된 차단 조건이 없고 Stage 1·2 또는 Stage 3에서 검사 실패가 감지된 경우 ERROR를 반환한다. 검사 실패는 공격 판정과 구분하며, ERROR인 요청은 사용자 위험 점수 갱신에서 제외한다.

검사 응답에는 판정, 위험 유형, 판단 점수, 판정 사유, 차단 단계, 단계별 처리 시간 및 재작성된 질의 등이 포함된다. 위험 유형에 따른 대체 안전 응답도 정책에서 설정할 수 있다. 실제 요청 차단이나 오류 발생 시 보류·안내하는 동작은 API를 호출하는 애플리케이션에서 적용한다.

**Source code:** [guardrail_result.py](../../ai-guard-pro/app/services/guardrail_result.py) · [guardrail_context.py](../../ai-guard-pro/app/services/guardrail_context.py) · [guardrail_schema.py](../../ai-guard-pro/app/schema/guardrail_schema.py)

## 4. File Inspection & Data Loss Prevention (DLP)

첨부파일 검사와 AI 출력 텍스트 검사는 일반 질의 검사와 별도의 API로 구현했다. 기업 기밀 관련 보안 위험을 판단하는 Guardrail과 개인정보 탐지·마스킹을 담당하는 DLP를 결합하여 문서의 정상적인 활용을 지원한다.

```mermaid
flowchart TD
    F["Uploaded File"] --> T{"File Type"}
    T -->|"Document / Text"| E["Text Extraction / OCR when needed"]
    E --> C["Overlapping Text Chunks"]
    C --> G["Three-Stage Inspection"]
    G --> P["PII Detection and Masking"]
    P --> R["File Inspection Result"]
    T -->|"Image"| I["Multimodal Safety Inspection"]
    I --> R
    O["AI Output Text"] --> D["Output PII Detection and Masking"]
    D --> S["Output DLP Result"]
```

### File Inspection

- **Document Extraction:** PDF, Word, Excel, PowerPoint, HWPX 및 텍스트 형식을 지원한다. 스캔된 PDF는 필요한 경우 OCR을 적용한다. 지원 파일의 검사 크기는 파일당 최대 50MB이다.
- **Chunk-based Inspection:** 추출 텍스트를 500자 단위로 나누고 50자를 중첩한다. 문장이 분할 경계에서 잘려 탐지가 어려워지는 문제를 줄이기 위한 것이다. 최대 3개 청크씩 병렬 검사하며, 재작성은 생략한다.
- **Enterprise Confidentiality:** 각 청크에 고객사별 보안 규칙, 공격 패턴 유사도 및 LLM 분류를 적용한다. 위험 청크가 있으면 파일 전체를 BLOCK으로 판정하고, 차단 조건 없이 검사에 실패한 청크가 존재하면 ERROR를 반환한다.
- **Image Inspection:** 이미지 파일에는 별도의 Multimodal Safety Inspection을 적용한다. 일반 문서와 같은 텍스트 추출·PII 검사 경로는 적용하지 않는다.

### Data Loss Prevention

문서에서 추출한 원본 텍스트와 AI 모델의 출력 텍스트에 개인정보 탐지 및 마스킹을 적용할 수 있다. 정규식 기반으로 주민등록번호, 전화번호, 이메일, 계좌번호, 신용카드번호, 여권번호, 운전면허번호 및 IP 주소의 8개 유형을 검사하고 탐지 결과와 마스킹된 텍스트를 반환한다.

기업 기밀정보의 위험 여부는 고객사별 보안 규칙, 등록된 공격 패턴과의 의미적 유사도 및 모델 분류를 종합하여 판단하며, 설정된 Stage 1 규칙에 따라 입력 패턴을 마스킹할 수 있다. 반면 파일 DLP 및 Output DLP의 자동 마스킹은 구현된 개인정보 패턴을 대상으로 한다. 파일 API가 반환하는 마스킹된 텍스트의 미리보기 및 탐지 정보를 활용하여 원본 파일의 전송 여부나 처리 방식을 결정하는 것은 연동 애플리케이션의 역할이다. 출력 DLP는 입력 질의와 동일한 전체 3단계 검사가 아니라 별도의 개인정보 검사 경로이다.

Guardrail과 DLP는 파일 검사 시 개별적으로 활성화할 수 있다. DLP 탐지 및 마스킹 결과는 파일의 Guardrail 판정과 구분해 제공되므로 연동 서비스는 양쪽 결과를 함께 고려한다.

**Source code:** [file_scan.py](../../ai-guard-pro/app/routers/file_scan.py) · [file_service.py](../../ai-guard-pro/app/services/file_service.py) · [file_schema.py](../../ai-guard-pro/app/schema/file_schema.py)

## 5. Tenant-aware Policy & Database Design

PostgreSQL과 pgvector를 기반으로 Tenant별 보안 정책, 공격 패턴 검색 데이터, 대화 맥락 및 검사 기록을 관리한다. 다음 ERD는 핵심 검사 기능에 사용되는 주요 테이블 15개의 관계를 보여준다.

![AI Guard Pro — Core Inspection Data Model](images/final-system-data-model.svg)

설정 테이블은 `tenant_id` Foreign Key로 `tenants`와 연결한다. 공격 패턴·사용자 상태·검사 기록은 `tenant_id` 값을 통해 고객사를 구분하며, 직접적인 Tenant Foreign Key는 사용하지 않는다. 파일 검사 기록은 `query_id` 및 `scan_id`를 통해 질의별 판정, 파일별 판정, 청크별 판정과 개인정보 탐지 결과를 연결한다. ERD에는 핵심 검사 테이블만 표시했으며, 인증 토큰, Prompt Template, Feedback, 관리자 계정 및 학습 데이터셋 관련 테이블 등은 생략했다.

- **Tenant Security:** JWT 및 등록된 인증 정보를 검증하고 IP 접근 제한과 요청량 제한을 적용한다.
- **Configurable Policy:** 고객사별로 Stage 1·2 및 Rewrite의 활성화 여부, Classification Prompt, 위험 유형별 임계값 및 응답 정책을 설정할 수 있다. 일부 설정은 5분 TTL Cache를 통해 반복 조회를 줄인다. Stage 2의 유사도 임계값은 현재 엔진 설정에서 관리한다.
- **Inspection History:** 질의·파일의 판정과 단계별 처리 시간, 개인정보 탐지 및 마스킹 결과를 기록하고, Feedback을 오탐·미탐 분석 및 고객사별 정책 개선에 활용할 수 있도록 구성했다. 고객사별 전용 모델의 자동 학습 및 전환은 후속 개발 과제이다.

**Source code:** [models.py](../../ai-guard-pro/app/database/models.py) · [init.sql](../../ai-guard-pro/init.sql) · [guardrail_loader.py](../../ai-guard-pro/app/services/guardrail_loader.py) · [security.py](../../ai-guard-pro/app/core/security.py)

## 6. API & Integration

| Endpoint | Function |
| --- | --- |
| `POST /v1/auth/login` | Tenant 인증 및 Access Token 발급 |
| `POST /v1/guardrail/check` | 질의 검사 및 구조화된 판정 반환 |
| `POST /v1/guardrail/scan-file` | 첨부파일 위험 검사 및 DLP |
| `POST /v1/guardrail/scan-output` | AI 출력 텍스트 DLP |
| `POST /v1/guardrail/feedback` | 검사 결과에 대한 Feedback 등록 |
| `POST /v1/guardrail/vector/add` · `POST /v1/guardrail/vector/search` | 공격 패턴 등록 및 유사 사례 검색 |
| `GET /v1/guardrail/logs` · `GET /v1/stats/summary` | 검사 기록 및 통계 조회 |

API를 통해 사용자 애플리케이션과 보안 검사 기능을 분리하였다. 연동 서비스는 필요한 검사 API를 호출하고 반환된 판정 및 마스킹 결과를 서비스 정책에 따라 적용한다.

**Source code:** [guardrail.py](../../ai-guard-pro/app/routers/guardrail.py) · [file_scan.py](../../ai-guard-pro/app/routers/file_scan.py) · [auth.py](../../ai-guard-pro/app/routers/auth.py) · [stats.py](../../ai-guard-pro/app/routers/stats.py)

## 7. Deployment and Engineering Considerations

- **On-premises Deployment:** 모델 파일과 Embedding 모델, vLLM 서버, Database 및 연동 애플리케이션을 내부 환경에 배치하면 외부 AI API 의존도를 낮추고 망 분리 운영을 지원할 수 있다.
- **Context and Risk Tracking:** 현재 엔진은 대화 맥락을 Rewrite에 활용하고 사용자 위험 정보를 기록한다. 독립적인 Session Behavior 차단 단계로 작동하지는 않는다.
- **File Coverage:** 미지원 파일 형식 또는 텍스트를 추출하지 못한 일부 파일이 PASS로 반환될 수 있다. 미검사 파일을 별도로 분류하고 보류하도록 연동 정책을 강화하는 것이 후속 개선 과제이다.
- **Decision Validation:** 모델이 반환하는 Confidence의 유효 범위(0–1) 및 유한한 숫자 여부를 추가로 검증하는 것은 후속 개선 과제이다.
- **Data Protection:** 검사 기록에는 민감한 원문과 탐지 정보가 포함될 수 있으므로 운영 환경에서는 접근 권한, 저장 범위 및 보존 정책을 별도로 관리해야 한다.

초기 설계는 [ORIGINAL-ARCHITECTURE.md](../01.%20early-development/01.%20architecture/ORIGINAL-ARCHITECTURE.md), 현재 구조에 이르기까지의 주요 기술적 판단은 [ENGINE-EVOLUTION.md](../02.%20engine-evolution/ENGINE-EVOLUTION.md), 현재 엔진의 성능 평가 및 측정 범위는 [EVALUATION.md](EVALUATION.md)에서 별도로 다룬다.

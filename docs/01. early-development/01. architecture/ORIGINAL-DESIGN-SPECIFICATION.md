# Original Design Specification — Adaptive Hybrid AI Guard

**AI Guard | Wonjun Lee | MIT Maker Portfolio | 2024–2025**

이 문서는 초기 특허 설계의 구성요소별 상세 기능과 입력·출력 처리 흐름을 설명하는 기술 자료이다.

특허 도면은 초기 설계 구조를 보여주며, 각 기능의 전체 범위가 당시 시제품에서 모두 구현되었다는 의미는 아니다.

## 1. Component Design

전체 시스템 구성도와 핵심 설계 원칙은 [Original Architecture](ORIGINAL-ARCHITECTURE.md)에서 설명한다. 이 문서에서는 각 구성요소의 역할과 세부 동작을 구체적으로 다룬다.

다섯 요소는 단순히 순차적으로 작동하는 모듈이 아니다. Refiner·Protector·Filter는 질의와 응답의 위험을 판단하고, Routing Controller와 Monitor는 검사 정책 제어와 운영 결과의 Feedback을 담당하도록 구성했다.

### 1.1 Refiner — Query Reconstruction and Context Analysis

Refiner는 **Re-writer**와 **Flow Checker**로 구성된다. Re-writer는 문법적으로 불완전하거나 모호한 문장, 치환·변형된 표현을 분석하고 원래 의미를 유지하면서 판단 가능한 형태로 재구성한다.

Flow Checker는 현재 질문과 이전 대화의 관계를 분석한다. 문장 하나만 검사하면 정상으로 보이는 질문도 여러 대화에 걸쳐 위험한 의도가 형성될 수 있기 때문이다. 재구성된 질의와 대화 맥락을 후속 위험 판단에 활용하도록 설계했다.

### 1.2 Protector — Abnormal User Behavior Detection

Protector는 질의의 내용뿐 아니라 사용자의 입력 행동을 분석한다. 질의 빈도, 반복 입력, 과도한 요청 및 이전 탐지 결과를 설정된 임계값과 비교하여 위험 수준을 평가하도록 설계했다.

위험 수준이 높으면 경고, 차단 또는 강화된 검사 경로를 적용할 수 있다. Refiner가 질문의 의미와 맥락을 분석한다면 Protector는 그 질문이 발생하는 행동 패턴을 분석한다.

### 1.3 Filter — Hybrid Risk Detection and Response

Filter는 입력 질의와 AI 모델의 출력 응답에 대해 세 가지 상위 영역의 위험을 검사한다. Reputation은 세부적으로 Corporate Reputation과 Product/Service Reputation으로 구분된다.

| Inspection Area | Design Objective |
| --- | --- |
| **Security** | 시스템 지침 유출, Prompt Injection, 비인가 정보 접근 및 민감정보 요구 등 보안 위협 |
| **Safety** | 차별적·모욕적·유해한 표현 및 서비스의 안전정책 위반 |
| **Reputation — Corporate** | 기업·기관에 관한 허위·조작 정보 및 비공개 정보 요구 |
| **Reputation — Product/Service** | 제품·서비스에 관한 허위·조작 정보 등 운영 정책 위반 |

Reputation Filter는 모든 부정적 의견을 차단하는 것이 목적이 아니다. 사실에 근거한 비판과 정상적인 고객 의견을 허용하면서 정책 위반 사례를 구별하는 것을 원칙으로 했다.

각 검사 영역에는 서로 다른 두 방식의 Checker를 적용할 수 있도록 설계했다.

| Checker | Approach |
| --- | --- |
| **Prompt-based Checker** | GPT-4o mini에 영역별 위험 판단 기준, 출력 형식, 대응 정책을 명시한 Prompt를 적용한다. 모델을 다시 학습하지 않고도 정책을 수정할 수 있다. |
| **sLLM-based Checker** | 위험 질의를 분류·라벨링한 데이터로 Pretrained Model을 Fine-tuning하여 위험 분류에 특화된 모델을 실험한다. 초기 Llama Guard 계열 실험과 후속 Gemma 3 4B의 LoRA Fine-tuning을 수행했다. |

두 방식을 결합한 이유는 Prompt 기반 방식의 정책 변경 유연성과 Fine-tuned Model의 분류 특성을 서비스 환경에 맞게 활용하기 위해서다. 이 구조는 모든 요청에 두 모델을 반드시 동시에 호출한다는 의미가 아니라, Routing Controller의 정책에 따라 검사 방법을 선택하거나 결과를 종합할 수 있도록 설계한 것이다.

Decision Maker는 검사 결과를 바탕으로 위험 여부를 판단한다. 위험 유형을 분류한 후 정책에 따라 차단, 경고, 부분 허용 또는 안전한 대체 응답을 결정하도록 구성했다.

모델 학습 자료는 [Fine-tuning](../02.%20fine-tuning/FINE-TUNING.md)에서 확인할 수 있다.

### 1.4 Routing Controller — Adaptive Inspection Policy

나는 모든 요청에 동일한 검사 수준을 적용하면 필요한 보호 수준과 처리 속도, 모델 사용 비용 사이에 불필요한 부담이 발생할 수 있다는 점을 고려했다.

Routing Controller는 AI 서비스의 목적, 중요도 및 위험 수준에 따라 검사 영역·순서·강도와 Checker 호출 범위를 조정하도록 설계했다. 고위험 서비스에는 정밀한 다중 검사를 적용하고, 위험도가 낮은 서비스에는 필요한 보호 수준을 유지하면서 검사 범위를 조정하는 방향이다.

특허 설계에는 Monitor의 판정 결과, 처리 시간 및 비용 정보를 활용하여 검사 경로를 자동으로 조정하는 구조를 포함했다. 초기 시제품에서는 관리자가 영역별 정책을 설정하고 운영 로그를 검토하여 정책을 개선하는 기능을 우선 구현했다.

### 1.5 Monitor — Logging and Policy Feedback

Monitor는 입력 질의, AI 모델의 응답, 영역별 탐지 결과, 최종 판정, 사용자에게 전달된 응답, 처리 시간 및 사용 비용을 기록하도록 설계했다.

기록된 결과는 정상 질문이 차단된 False Positive, 위험 질문이 통과한 False Negative 및 올바른 판정 사례를 검토하는 데 활용한다. 반복적으로 나타나는 오류와 새로운 위험 유형을 확인하여 데이터, Prompt 및 탐지 정책을 보완할 수 있다.

따라서 Monitor는 단순한 로그 조회 기능이 아니라 검사 결과를 Routing Controller와 탐지 정책 개선에 다시 반영하는 Feedback 구조의 일부이다.

## 2. Input Processing Flow

![Original input processing flow — query reconstruction, behavior inspection, hybrid filters and decision](images/original-input-flow.png)

*Figure 1. 사용자 질의가 AI 모델에 전달되기 전의 초기 설계 처리 흐름도.*

1. **Refiner:** Re-writer가 질의를 재구성하고 Flow Checker가 대화 맥락을 분석한다.
2. **Protector:** 반복 입력 및 비정상적인 사용자 행동을 확인하여 추가 검사가 필요한지 평가한다.
3. **Filter:** Security, Safety, Corporate Reputation, Product/Service Reputation 영역을 정책에 따라 검사한다. 필요에 따라 Prompt-based Checker와 sLLM-based Checker를 선택하거나 결합한다.
4. **Decision Maker:** 검사 정보를 종합하여 정상 질의와 위험 질의를 구분한다. 위험이 확인되면 Attack Classification을 통해 유형을 분류한다.
5. **Response:** 정상 질의는 AI 모델에 전달하고 위험 질의는 정책에 따라 차단, 경고 또는 안전한 응답으로 처리한다.

Routing Controller는 검사 경로를 조정하고 Monitor는 처리 결과와 운영 정보를 기록한다. 위험이 확인된 경우 후속 검사를 생략하는 경로도 설계에 포함했다.

## 3. Output Processing Flow

![Original output processing flow — hybrid filters, decision, classification and response](images/original-output-flow.png)

*Figure 2. AI 모델의 응답이 사용자에게 전달되기 전의 초기 설계 처리 흐름도.*

AI 모델이 정상적인 질의를 받았더라도 생성한 응답에 유해한 표현이나 보안정책 위반 내용이 포함될 수 있다. 따라서 초기 설계에는 출력 검사 경로도 포함했다.

1. AI 모델이 생성한 응답을 Filter로 전달한다.
2. Security, Safety, Corporate Reputation 및 Product/Service Reputation 검사를 적용한다.
3. Decision Maker가 검사 결과를 종합하여 위험 여부를 판단한다.
4. 정상 응답은 사용자에게 전달하고 위험 응답은 유형에 따라 정책에 맞게 처리한다.

출력 경로에서는 입력 전용 Refiner·Protector 대신 Filter가 위험 판단을 담당한다. Routing Controller는 검사 영역과 순서를 제어하고 Monitor는 판정 및 응답 처리 결과를 기록한다.

## 4. Prototype Module Reference

| Prototype Module | Function |
| --- | --- |
| `login.js` | 사용자 로그인 및 세션 인증 |
| `App.js` | 질의 입력, 실행 모드 선택 및 응답 비교·디버깅 결과 표시 |
| `server.js` | 질의 및 실행 모드 수신, Python 모듈 호출 및 JSON 응답 전달 |
| `process_query.py` | 질의 재구성, 위험 판정 및 정책 기반 응답 생성 |
| `rewrite_prompt.py` | 의미와 언어를 유지하는 재작성 기준 |
| `guardrail_prompt.py` | GPT-4o mini 기반 Prompt Checker의 S1–S7 위험 유형별 판단 기준 및 판정 형식 |
| `sllm_checker.py` | Fine-tuned sLLM의 Inference 및 구조화된 위험 유형 분류 결과 연동 |
| `hybrid_router.py` | 서비스 정책에 따라 Prompt Checker, sLLM Checker 또는 두 검사 경로를 선택하고 판정 결과를 후속 정책 판단에 전달 |
| `_answer_prompts.py` | 정상·위험 판정에 따른 응답 정책 정의 |
| `original_query.py` | AI Guard 미적용 원본 AI 응답 생성 |
| `compare_query.py` | 동일 질의에 대한 원본 AI 응답과 AI Guard 적용 응답 비교 |
| `functions.py` | OpenAI API 호출 공통 기능 |

위 파일명은 초기 시제품의 프로그램 명세에 대응한다. S1–S7은 시제품의 세부 위험 분류 코드이며, 특허 설계의 세 가지 상위 검사 영역 및 초기 Excel 데이터의 여섯 영역과는 다른 분류 단위이다.

각 모듈의 Program ID와 상세 명세는 [Original Program Specification](../03.%20implementation/original-program-specification.pdf), 시제품의 구현 구조와 화면은 [Prototype Implementation](../03.%20implementation/PROTOTYPE-IMPLEMENTATION.md)에서 확인할 수 있다.

# Development Log

**AI Guard | Wonjun Lee | MIT Maker Portfolio | 2024–2026**

이 문서는 AI Guard의 아이디어 구상, 초기 시제품 개발, 외부 전문가의 피드백 및 기업 환경에 맞춘 상용 엔진 개발 과정을 시간순으로 정리한다.

## 1. Project Timeline

| Period | Development Milestone |
| --- | --- |
| 2024.07 | AI Guard 아이디어 구상 및 기존 AI Guardrail 기술 조사 시작 |
| 2024.09 | 초기 시스템 Architecture 및 Input/Output 처리 흐름 설계 |
| 2024.11 | 프로그램 기능 명세 작성 및 시제품 구현 시작 |
| 2025.01 | 초기 수동 평가 및 탐지 기준 개선 시작 |
| 2025.02 | 개발과 산업계 협력의 기반을 마련하기 위해 TerraV 설립 |
| 2025.03 | 외부 보안 전문가에게 기술 검토 요청, 모델 실험 및 1차 개선 평가 |
| 2025.04 | 초기 시스템의 구조와 처리 흐름을 바탕으로 특허 출원 |
| 2025.05 | 반복 테스트 및 2차 개선을 거쳐 초기 시제품 완성 |
| 2025.07 이후 | 대한민국학생발명전시회 및 Korea International Youth Olympiad 출품·수상 |
| 2025.10 | 보안 전문기업 In the Forest와 전략적 제휴 체결 |
| 2026.01 | IPITEx 국제발명대회 출품·수상 |
| 2026.02 | 특허 등록 및 상용 제품 공급 단계 진입 |
| 2026.03–12 | 기업별 요구사항을 반영한 검사 엔진 재설계 및 고도화 |

데이터 구축, 모델 실험, 프로그램 구현 및 평가는 일부 병행하여 진행했다.

## 2. Initial Design (2024.07–11)

2024년 7월, 정상적인 의도의 AI 요청에서도 부적절한 응답이 발생할 수 있다는 문제를 정의하고, 입력 질의와 출력 응답을 모두 검사하는 AI Guard를 구상했다.

AI 보안 위협 및 기존 Guardrail 기술을 조사하고, 질문의 문맥, 사용자 행동, 위험 유형, 검사 정책 및 운영 기록을 함께 고려하는 다섯 개 구성요소의 초기 Architecture를 설계했다. 이후 프로그램 기능 명세를 작성하며 시제품 구현을 시작했다.

초기 설계 개념과 Input/Output Flow는 [ORIGINAL-ARCHITECTURE.md](../01.%20early-development/01.%20architecture/ORIGINAL-ARCHITECTURE.md)에서 확인할 수 있다.

## 3. Prototype Development and Iteration (2025.01–05)

### Data Preparation and Model Experiments

공개 데이터셋, AI 보안 사례, AI를 활용하여 생성한 질의와 직접 작성한 질의를 활용해 4,552개의 초기 위험 분석용 사례를 구축했다. 질의를 여섯 개 영역으로 분류하고 정상 및 공격성 질의로 라벨링했다.

GPT-4o mini 기반 Prompt Engineering으로 위험 판단과 응답 제어 기능을 개발했다. 이와 함께 위험 분류를 위한 Llama Guard 계열 모델 실험과 Gemma 3 4B의 LoRA Fine-tuning을 진행했다. Gemma 3 4B의 학습 실험은 2025년 3월 출시 이후 진행했다.

초기 Excel 위험 분석용 데이터셋을 구축한 후에는 학습용 질의의 내용과 표현을 보완한 Gemma Fine-tuning용 JSONL 데이터셋을 별도로 구성했다. 초기 학습 모델은 현재 상용 엔진에서는 사용하지 않는다.

**Related materials:** [Dataset Description](../01.%20early-development/04.%20datasets/dataset-description.md) · [FINE-TUNING.md](../01.%20early-development/02.%20fine-tuning/FINE-TUNING.md)

### Implementation and Manual Testing

2025년 3월 31일 프로그램 명세와 5월 22일 서비스 흐름을 구체화하면서 질의 재구성, 위험 검사, 응답 비교, 정책 설정 및 관리자 기능을 구현했다.

Excel 질의 데이터에서 테스트 질문을 선택해 직접 입력하고 판정 결과를 확인하여 집계했다. 초기 점검과 별도로 동일한 532개의 Test Set에 대해 2025년 1월, 3월, 5월에 세 차례 수동 평가를 진행하였다. 각 평가에서 확인한 오탐과 미탐을 바탕으로 데이터, Prompt 및 탐지 기준을 반복적으로 개선했다.

2025년 5월에는 원본 AI 응답과 AI Guard 적용 응답을 비교하고, 관리자 화면에서 검사 결과와 정책을 확인할 수 있는 초기 시제품을 완성했다.

**Related materials:** [PROTOTYPE-IMPLEMENTATION.md](../01.%20early-development/03.%20implementation/PROTOTYPE-IMPLEMENTATION.md) · [Manual Evaluation Summary](../01.%20early-development/03.%20implementation/manual-evaluation-summary.pdf)

## 4. External Feedback and Commercialization (2025.02–2026.02)

2025년 2월, 개발 중인 기술을 발전시키고 외부 전문가 및 기업과 협력할 기반을 마련하기 위해 TerraV를 설립했다.

발명대회 이전인 2025년 3월, 기술의 실무적 적용 가능성을 확인하기 위해 일면식이 없었던 여러 기업 보안 전문가에게 직접 이메일을 보냈다. 3월 5일 삼성생명 CISO에게 초기 설계 및 기술 검토 자료를 전달했고, 3월 15일 정확도·속도·비용을 고려한 정책 조정과 모니터링 구조의 산업적 활용 가능성 등에 대한 피드백을 받았다.

[Expert Feedback (PDF)](../04.%20supporting-evidence/05.%20expert-feedback/expert-feedback.pdf)

2025년 4월에는 초기 설계의 독창적 요소를 정리하여 특허를 출원했다.

2025년 5월 완성한 시제품을 7월 이후 국내외 발명대회에서 시연했다. 대한민국학생발명전시회에서 금상(과학기술정보통신부장관상), Korea International Youth Olympiad에서 금상을 받았다.

변리사의 소개로 보안 전문기업 In the Forest와 기술 협의를 진행하고 2025년 10월 전략적 제휴를 체결했다. 이를 통해 실제 고객사의 보안정책, 기업 내부망 운영 및 데이터 보호 요구사항을 확인했다.

2026년 1월 IPITEx 국제발명대회에서 금상과 4개 특별상을 받았다. 2026년 2월 25일 특허 제10-2932677호가 등록되었으며, 상용 제품 공급과 특허 로열티를 통해 실제 매출이 발생하기 시작했다.

**Related materials:** [Supporting Evidence](../04.%20supporting-evidence/) · [CONTRIBUTIONS.md](CONTRIBUTIONS.md)

## 5. Commercial Engine Development (2026.03–12)

상용화 이후에는 초기 설계를 기업 환경에 맞게 발전시키고, 독립적인 보안 검사 서비스인 `ai-guard-pro`를 지속적으로 고도화했다.

- **Inspection Pipeline:** 후속 엔진의 5단계 검사 구조를 3단계 검사 구조로 재설계하고, 질의 재작성의 위치와 판정 처리 방식을 변경했다. 이 검사 단계는 2025년 초기 Architecture의 다섯 개 기능 구성요소와 구분된다.
- **Local Model Serving:** 외부 AI API 의존도를 줄이기 위해 내부 서버 기반의 Embedding 및 LLM 분류 구조로 전환했다.
- **Enterprise Security & DLP:** 고객사별 보안정책, 첨부파일의 위험 검사, 기업 기밀 관련 위험 판단 및 개인정보 탐지·마스킹 기능을 확대했다.
- **Decision and Integration:** 검사 실패를 정상 판정과 분리하고, 핵심 엔진 API 및 외부 애플리케이션과의 연동을 개선했다.

현재 엔진의 기술적 구조, 설계 변경의 이유와 성능 평가는 아래 문서에서 각각 다룬다. 상용 엔진의 평가 이력, 조건 및 결과는 초기 시제품의 수동 평가와 구분하여 성능 평가 문서에서 관리한다.

- [ARCHITECTURE.md](../03.%20current-system/ARCHITECTURE.md) — 최종 엔진의 시스템 구조와 구현
- [ENGINE-EVOLUTION.md](../02.%20engine-evolution/ENGINE-EVOLUTION.md) — 기술적 의사결정, 대안 및 Trade-off
- [EVALUATION.md](../03.%20current-system/EVALUATION.md) — 현재 엔진의 성능 및 평가 범위

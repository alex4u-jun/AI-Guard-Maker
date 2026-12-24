# Original Architecture — Adaptive Hybrid AI Guard

**AI Guard | Wonjun Lee | Original Design | 2024–2025**

2025년 5월, 나는 사용자의 질문을 분석하여 위험 여부를 판단하고 AI 응답을 안전하게 제어하는 AI Guard의 초기 시제품을 완성했다. 아이디어 구상부터 시스템 설계, 위험 데이터 분류, 모델 실험 및 사용자·관리자 화면 구현까지 직접 진행했다.

## 1. Original Design Concept

초기 AI Guard는 사용자와 AI 모델 사이에서 입력 질의와 출력 응답을 검사하는 보호 계층으로 설계했다. 다음 그림은 다섯 구성요소와 Prompt-based Checker 및 sLLM-based Checker가 연결되는 초기 시스템 구조를 보여준다.

![Original Adaptive Hybrid AI Guard Architecture](images/AI%20Guard%20Design%20Concept.jpg)

*Figure 1. 초기 AI Guard의 전체 설계 구성도.*

## 2. Design Principles

초기 설계는 단일 필터에 의존하지 않고 질문의 맥락, 사용자 행동, 위험 유형과 운영 조건을 함께 고려하는 구조였다.

| Component | Core Function |
| --- | --- |
| **Refiner** | 질의 재구성 및 대화 맥락 분석 |
| **Protector** | 반복적·비정상적인 사용자 행동 탐지 |
| **Filter** | Security, Safety, Reputation 영역의 위험 판단 및 대응 |
| **Routing Controller** | 정확도·속도·비용을 고려한 검사 정책 조정 |
| **Monitor** | 처리 결과 및 운영 정보 기록, 정책 개선 지원 |

이 구조의 기술적 설계 원리는 다음과 같다.

- **Hybrid Detection:** GPT-4o mini 기반 Prompt Checker의 정책 변경 유연성과 Fine-tuned sLLM의 위험 분류 특성을 결합하는 구조를 설계했다. Llama Guard 계열 모델 실험과 Gemma 3 4B의 LoRA Fine-tuning을 진행했다.
- **Adaptive Routing:** 서비스 목적과 위험 수준에 따라 검사 영역·순서와 모델 호출 범위를 조정하여 정확도, 응답 시간과 비용 사이의 Trade-off를 고려했다.
- **Bidirectional Inspection:** 사용자 질의뿐 아니라 AI 모델의 출력 응답도 위험 검사 대상으로 설계했다.

위 그림은 초기 특허의 전체 설계 개념이다. 시제품에서는 GPT-4o mini 기반 Prompt Checker와 Fine-tuned sLLM Checker를 Hybrid Detection의 두 검사 경로로 연동했다. 서비스 정책에 따라 검사 경로를 선택하고 판정 결과를 후속 응답 처리에 전달했으며, 질의 재구성, 원본 응답 비교 및 관리·모니터링 기능도 구현했다. 특허 설계에 포함된 전체 기능과 시제품의 구현 범위는 구분한다. 상세 설계와 시제품 구현 자료는 아래에서 확인할 수 있다.

## 3. Technical References

- [Original Design Specification](ORIGINAL-DESIGN-SPECIFICATION.md) — 구성요소별 상세 설계 및 Input/Output 처리 흐름
- [Fine-tuning Materials](../02.%20fine-tuning/FINE-TUNING.md) — 초기 위험 분류 모델 학습 자료
- [Prototype Implementation](../03.%20implementation/PROTOTYPE-IMPLEMENTATION.md) — 초기 프로그램 명세서 및 구현 화면

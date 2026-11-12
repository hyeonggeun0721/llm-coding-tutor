# 작업 로그: 논리 오류 데이터 탐색 (2026-11-12)

군집화를 시작하기 전에 C-Pack-IPAs 의미 오답을 살펴봤고, 계획을 바꿀 만한 사실 두 가지를 찾았다.

- 스크립트: `experiments/logic/cpack_pairs.py`, `experiments/logic/cpack_labels_and_outputs.py`
- 결과: `results/datasets/cpack_pairs_categories.txt`, `results/datasets/cpack_labels_and_outputs.txt`

## 1. 의미 오답의 절반은 출력 형식 문제다
실행 출력이 있는 오답 2,498개를 기대 출력과 비교했다.

| 판정 (규칙, ML 없음) | 개수 | 비율 |
|---|---|---|
| 공백·줄바꿈만 다름 | 991 | 39.7% |
| 정답 출력 + 추가 문구 (입력 안내 문구 등) | 314 | 12.6% |
| 값이 틀림 (적어도 한 테스트) | 1,193 | 47.8% |

- 사람 라벨과 비교하면 "공백·줄바꿈만 다름" 110개 중 102개가 Presentation Error로 라벨링돼 있다.
- 출력 형식 문제는 군집화나 LLM 없이 출력 비교만으로 확실하게 진단할 수 있다.

## 2. 사람이 단 결함 라벨 334개가 있다
오답 폴더 일부에 `info.md`가 있고, 결함 줄, 결함 유형, 고친 코드(`_fixed.c`)가 적혀 있다.
- 334개, 과제 10개, 연도 3개. 결함 1개짜리 186개, 2개 이상 148개.
- 결함 유형 상위: Incorrect Output 210, Presentation Error 167, Uninitialized Variable 35, Wrong Expression 31, Wrong Comparison Operator 27, Variable Misuse 15, Incorrect Input 14, Wrong Literal 12, Wrong Binary Operation 10.

## 3. 같은 학생의 오답 → 정답 쌍 590개
규칙으로 고친 내용을 분류하면 출력 문자열·서식 수정이 20.3%로 가장 많다. 바뀐 줄이 많은 쌍은 규칙 분류가 거칠다.

## 결정 (2026-11-12)
- 논리 오류 진단을 "출력 비교 규칙 + 결함 라벨 기반 검색"으로 바꾼다. 군집화는 쓰지 않는다.
- 발표는 데이터마이닝 기법 소개보다 성능과 학습 효과 개선을 중심으로 한다.

## 4. 결함 라벨 검색 평가 (같은 날 추가)
- 스크립트: `experiments/logic/fault_retrieval_eval.py` / 결과: `results/datasets/fault_retrieval_eval.txt`
- 라벨 오답 335개 중 원인 유형(Incorrect Output, Presentation Error 제외)이 있는 136개를 하나씩 빼 놓고, 같은 과제의 다른 라벨 오답 중 가장 비슷한 것과 원인 유형이 겹치는지 봤다.
- 처음에는 TF-IDF가 58.1%로 높았지만, 같은 학생의 다른 제출을 후보에서 빼자 28.7%로 떨어졌다. 같은 학생이 같은 버그를 반복 제출해 부풀었던 숫자다.

| 방법 (같은 학생 제외) | top1 원인 유형 일치 | top3 |
|---|---|---|
| 과제별 최빈 유형 | 19.9% | — |
| 무작위 | 25.7% | 45.6% |
| TF-IDF (프로그램 전체) | 28.7% | 47.1% |
| 테스트 결과 패턴 | 30.1% | 49.3% |
| 테스트 패턴 + TF-IDF | 35.3% | 55.1% |

- 다른 학생의 비슷한 오답에서 결함 유형을 가져오는 방식은 무작위보다 조금 나은 수준이다. 평가 136개라 10%p 차이도 우연일 수 있다.
- 결론: "결함 라벨 검색"을 논리 오류 진단의 중심으로 쓰기는 어렵다. 대안(실패한 테스트 기반 위치 찾기)과 그 평가는 `2026-11-12_logic_localization.md`.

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

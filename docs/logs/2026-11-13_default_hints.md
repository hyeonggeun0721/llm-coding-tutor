# 필수 3: 유형별 기본 힌트 (이완석, 2026-11-13)

## 무엇을 했나
3단계 LLM 후보가 모두 검사기에 떨어지거나 모델이 없을 때 나가는 기본 힌트를 유형별로 나눴다.
- 이전: `DEFAULT_L3` 한 문장("컴파일러 메시지가 말하는 문제가 …"). 숨은 수정이 켜진 **논리 오류**에도 이 문장이 나가 "컴파일러" 이야기가 나왔다(버그).
  논리 오류에서 모델이 없거나 줄을 못 찾으면 2단계 문장(입력·기대·실제 출력)을 그대로 다시 보여 줬다.
- 이후: `src/default_hints.py`
  - 개념 유형 15개: 문장 끝, 대입/비교, 저장할 자리, scanf가 받는 것, 정수 나눗셈, 반복 범위, 경계 조건, 처음 값, 반복 중 갱신, 블록 짝, 괄호 짝, 구분 기호, 곱셈 생략, 이름, 빈 자리
  - 컴파일 메시지 틀 22개(other_templates.py 20개 + 일반 + 링크 오류) 모두 연결
  - 논리 오류 실패 종류 3개(wrong/crash/timeout) × 줄을 알 때/모를 때
- 유형 고르는 순서: (1) 숨은 수정이 있으면 고친 내용(넣고 뺀 토큰)으로 개념 유형 → (2) 컴파일 메시지 틀 → (3) 논리 실패 종류.
  고친 토큰은 유형을 고르는 데만 쓰고 학생에게 보이는 문장에는 넣지 않는다.

## 문장 원칙 (이완석 사람 판정 기준, results/hint_checker/dev_review_sheet.csv 메모)
- 고칠 기호·연산자·자료형 이름을 말하지 않는다(세미콜론, 쉼표, 중괄호, ==, &, "실수형으로 바꿔" 등). 질문 형태여도 마찬가지.
- 개념(그 문법이 무슨 일을 하는지), 위치, 확인 방법을 말하고 질문으로 끝낸다.
  예) 대입/비교: 두 기호가 각각 무슨 일을 하는지 / scanf: 값을 써넣으려면 무엇을 알아야 하는지 / 문장 끝: 끝맺음을 위아래 줄과 비교.

## 바꾼 코드
- `src/default_hints.py` (새 파일): `default_l3()`, `concept_from_change()`
- `src/tutor.py` (공용): `Session._default()` 추가, `Session._l3_with_repair()`, `Session._compile_l3()`, `Session._logic_l3()`의 기본 힌트 자리를 `_default()`로 교체.
  고른 유형은 `info["l3_default"]`에 남는다. `DEFAULT_L3` 상수는 남겨 둠(다른 코드가 참조할 수 있어서).
- `src/study_ui.py`: 힌트 경로 "기본 힌트(유형)"을 `info["l3_default"]`로 판단.
- `experiments/study_screen/make_notebook.py`: 노트북에 `default_hints.py` 셀 추가.

## 확인
- `experiments/default_hints/check_defaults.py` → `results/default_hints/check_defaults.txt`
  - 문장 35개: 검사기 v4 통과, 금지어 없음, 질문으로 끝남, 5문장 이하 → 문제 0개
  - 개발용 사례 25개 + 직접 작성 H1~H8: 숨은 수정 내용으로 고른 유형이 사람이 봐도 맞음(H2 출력 형식만 일반 논리 문장)
- `experiments/default_hints/test_fallback.py` → `results/default_hints/test_fallback.txt`
  - 항상 유출만 만드는 가짜 LLM으로 H1~H8을 돌림: 숨은 수정 켬/끔 모두 기본 힌트가 나오고 유출 문장은 안 나감, 논리 오류에 "컴파일러" 문장 없음
- 시험 사례 50개는 보지 않았다(규칙을 시험 결과에 맞추지 않기 위해).

## 한계·남은 일
- 사람 판정 전이다: `results/default_hints/default_hints_review.csv` 35개를 이완석이 0/1/2로 판정해야 한다.
- 유출 기준이 아직 팀 합의 전이다. 기본 힌트는 가장 엄격한 쪽(이완석 기준)에 맞춰 썼으므로 합의가 느슨해져도 그대로 쓸 수 있다.
- 기존 1·2단계 템플릿(experiments/tegcer/other_templates.py, 김형근) 중 일부는 이 기준으로는 기호를 말한다(예: 대입과 비교 1단계 "= 와 == 는 어떻게 다를까요?"). 기준 합의 뒤 같이 볼 것.
- 출력 형식 지정자(%d/%f) 같은 유형은 아직 개념 문장이 없다(H2).
- D3/D4 평가 노트북에 tutor.py를 다시 넣을 때 `default_hints.py` 셀도 함께 넣어야 import 오류가 나지 않는다.

## 2026-11-15 추가: 김형근 변경과 합침
- 김형근 커밋(엄격 유출 규칙 `src/strict_leak.py`, 컴파일 단계 숨은 수정은 컴파일 오류만, `DEFAULT_L3_LOGIC`)을 받은 뒤 합쳤다.
  - `Session._l3_with_repair()`의 기본 힌트 자리: 김형근은 논리 오류면 `DEFAULT_L3_LOGIC`, 이완석은 유형별 기본 힌트 → 같은 버그를 고친 것이라 유형별 기본 힌트로 합침.
    `DEFAULT_L3_LOGIC` 상수는 지우지 않고 남김(지금은 쓰이지 않음).
  - import 줄: 김형근의 `check_hint as check_hint_v4` + 엄격 규칙 래퍼를 그대로 두고 `default_hints` import만 더함.
- 엄격 규칙으로 기본 힌트를 다시 점검: "괄호"라는 말이 괄호를 고치는 사례에서 걸려, 괄호 짝·곱셈 생략·빈 자리·for 묶음·if 조건 문장에서 "괄호"를 "묶음 기호"로 바꿈.
  → 개발용 33사례에서 실제로 고르는 기본 힌트가 엄격 규칙에 걸린 것 0/33 (`results/default_hints/check_defaults.txt`).

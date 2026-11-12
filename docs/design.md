# 설계안 (추천안 — 팀 확정 전)

> 상태: **초안**. 아래 수치는 실험 근거를 바탕으로 한 추천이며, 팀이 함께 확정한다.
> 근거 데이터: `experiments/samples/`(초보자 실수 15종), `results/gcc_error_catalog_raw.txt`(gcc 13.3 `-Wall -Wextra` 결과)

## 1. 컴파일 오류 유형 — 추천: 6가지

gcc로 초보자 실수 15종을 컴파일한 결과, 메시지가 아래 6유형으로 나뉨.

| # | 유형 | 대표 메시지 | 샘플 |
|---|---|---|---|
| 1 | 문법 (구분자·괄호) | `expected ',' or ';' before ...`, `expected declaration or statement at end of input` | e01, e05 |
| 2 | 선언·정의 (미선언·include 누락·재선언) | `'x' undeclared`, `implicit declaration of function`, `redefinition of 'a'`, `return type defaults to 'int'` | e02, e03, e07, e14, e15 |
| 3 | 타입 불일치·const | `makes pointer from integer without a cast`, `assignment of read-only variable`, `initializer-string ... too long` | e04, e09, e12 |
| 4 | 함수 호출 (인자 수·형식) | `too few arguments to function` | e08 |
| 5 | 입출력 형식 (printf/scanf) | `format '%d' expects argument of type 'int *'`, `format '%s' expects ...` | e06, e13 |
| 6 | 논리·실행 위험 경고 | `control reaches end of non-void function`, `'u' is used uninitialized`, `comparison with string literal` | e10, e11, e12 |

관찰:
- 15개 중 **error는 5개뿐**이고 나머지는 warning. 초보자 실수 상당수가 경고로만 나와 `-Wall -Wextra`가 필수.
- 한 코드에서 여러 메시지가 함께 나옴(예: e01은 error + 미사용 변수 warning). 힌트는 **가장 먼저 고칠 1개**만 다루는 것이 적절.
- 배열 범위 초과(e11 `a[5]`)는 컴파일 타임에 잡히지 않음 → 실행 오류는 이번 범위 밖(후속 확장).
- 유형 6은 "컴파일은 되지만 위험" 성격이라 별도 유형으로 분리하는 것을 추천.

## 2. 힌트 단계 — 추천: 3단계

1. **위치·종류**: 몇 번째 줄 근처에서, 어떤 종류의 문제인지 (정답·수정코드 없음)
2. **원인 개념**: 왜 그 오류가 나는지 개념 설명 (한국어, 초보자 용어)
3. **수정 방향**: 어떻게 고치면 되는지 방향 제시 (완성 코드는 직접 보여주지 않음)

- 학생이 다음 단계를 직접 요청해야 열리도록 해 스스로 고칠 기회를 우선 보장.
- 4단계(완성 코드 공개)는 기본 제공하지 않고, 필요 시 사용자 실험 결과를 보고 추가 여부 결정.

## 3. 역할 분담 (2인)

**확정: 김형근 = A(튜터 로직), 팀원 = B(실험·평가).** 세부 항목은 아래 추천안 기준.

| 역할 | 담당 |
|---|---|
| A | 튜터 로직: gcc 실행 → 오류 파싱·유형 분류 → LLM 프롬프트 → 단계별 힌트 출력 |
| B | 실험·평가: 무료 API 비교, 힌트 품질 평가표, 후배 사용자 실험(12월), 보고서·발표 자료 |
| 공통 | 설계안 확정, 최종 발표 |

## 4. 다음 단계
- 무료 API 비교 실험 (`experiments/`에 설계 후 수행)
- 위 추천안에 대한 팀 확정 (결정 사항은 이 문서에 기록)

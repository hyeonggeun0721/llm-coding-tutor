# 2026-11-12 "기타" 컴파일 오류의 1·2단계 템플릿

## 배경
UniXcoder 분류기는 시험 제출의 55.5%를 "기타"(확신 0.8 미만 또는 56개 밖 유형)로 넘긴다. 이 제출들도 1·2단계 힌트를 LLM 없이 줘야 하므로, 컴파일러 메시지 틀별 템플릿을 만들었다.

## 방법
- 메시지 틀: clang 첫 오류 메시지에서 학생이 지은 이름·타입·숫자를 지우고 기호와 제어 키워드는 남김. `experiments/tegcer/other_message_stats.py`
- "기타" 근사: 노트북의 UniXcoder 예측은 저장하지 않았으므로, 같은 80/20 분할에서 TF-IDF+SVM 기준선이 기타로 예측했거나 점수가 낮은 제출을 같은 비율(55.5%, 2,344개)만큼 골랐다.
- 틀 순위는 학습 분할의 56개 밖 제출 빈도로 정했다(시험 분할을 보지 않음). 상위 20개 틀에 전용 템플릿, 나머지는 일반 템플릿. `experiments/tegcer/other_templates.py`
- 원칙: 메시지만으로 원인이 하나로 정해지지 않는 틀은 고칠 방법을 단정하지 않고 볼 곳만 좁힌다. 고칠 토큰과 메시지 속 "did you mean" 제안은 쓰지 않는다. 두 단계 모두 질문으로 끝낸다.

## 결과 (`results/tegcer/other_message_stats.txt`, `other_templates_eval.txt`)
| 상위 틀 수 | 기타 근사를 덮는 비율 |
|---|---|
| 5 | 59.9% |
| 10 | 68.6% |
| 20 | 79.0% |
| 30 | 84.9% |

- 상위 3개 틀이 기타의 54%다: expected expression 22.5%, use of undeclared identifier 18.1%(비슷한 이름 제안 포함 20.4%), expected ')' 13.7%. 셋 다 가장 흔한 수정이 8~38%뿐이라 분류기가 유형을 못 정하는 이유와 같다.
- 템플릿 20개 적용: 전용 템플릿 81.5%, 일반 템플릿 18.5%.
- 2단계가 가리키는 줄(컴파일러 첫 오류 줄) = 학생이 실제 고친 줄: 89.8%. 낮은 틀은 void 함수의 return 44%, 배열이 아닌 값 62%, 함수 밖 코드 73%.
- 검사기 정답 유출: 0/2,344 (두 단계 모두). 템플릿이 고칠 토큰을 쓰지 않도록 만들었으니 당연한 결과이고, 내용이 맞는지와 쓸모 있는지는 아직 재지 않았다.
- 팀원 블라인드 채점용 표본 40개: `results/tegcer/other_templates_review_sample.csv` (정확성·유용성·비유출 0~2점 칸).

## 발견: 실행 시 gcc 메시지는 학습 데이터와 다르다
분류기와 템플릿은 TEGCER의 clang 메시지(2015년 무렵)로 만들었는데, 설계의 컴파일·실행 부품은 gcc를 쓴다. TEGCER 무작위 500개를 다시 컴파일해 비교했다. `experiments/tegcer/compiler_message_match.py`

| 컴파일러 | 첫 오류 줄 같음 | 메시지 틀 같음 |
|---|---|---|
| clang 18 | 94.4% | 88.8% |
| gcc 13 | 92.6% | 4.0% |

- gcc 메시지는 형식이 다르다. 예: use of undeclared identifier 'X' → 'X' undeclared (first use in this function), expected ';' after expression → expected ';' before 'return'.
- 진단(분류기 입력, 템플릿 선택)은 clang 메시지로 해야 한다.

## 결정 (2026-11-12)
- 컴파일·실행 부품을 gcc에서 clang으로 바꾼다(팀 승인). Colab에는 `apt-get install -y clang`으로 설치한다.

## 한계
- 기타 근사는 기준선으로 만든 것이라 UniXcoder가 실제로 넘기는 제출과 조금 다를 수 있다.
- 템플릿 문구의 정확성·유용성은 사람 채점 전이다.

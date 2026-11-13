# 파일 담당 표

같은 파일을 동시에 고치지 않도록, 작업을 시작하기 전에 여기에 담당 파일을 적는다.
공용 파일(`PROGRESS.md`, `docs/design.md`)은 고치기 직전에 최신 내용을 받아 오고, 고친 뒤 바로 커밋한다.

마지막 갱신: 2026-11-12

| 담당 | 역할 | 파일·폴더 |
|---|---|---|
| 김형근 | 진단·검색 | `experiments/tegcer/`, `results/tegcer/`, `experiments/datasets/`, `results/datasets/`, `experiments/logic/`, `results/logic/`, `experiments/eval/`, `results/eval/`, `experiments/user_study/`(실험 재료), 분류기·검색 코드 (위치 정해지면 추가) |
| 이완석 | 힌트 생성·검사 | `experiments/test_cases/`, `results/test_cases/`, `docs/logs/*_test_cases.md`, 힌트 프롬프트·검사기 코드 (위치 정해지면 추가) |
| 공용 | — | `PROGRESS.md`, `docs/design.md`, `docs/file_ownership.md`, `README.md`, `docs/user_study/`, `src/tutor.py`, `demo/` (전체 연결: 진단·검색 부분은 김형근, 힌트 프롬프트·검사 부분은 이완석이 고친다) |

## 진행 중인 작업
완료된 작업은 `PROGRESS.md` 작업 로그를 본다.

| 담당 | 작업 | 시작 |
|---|---|---|
| 이완석 | **[후배 실험 전 필수 1] 실험용 화면**: Colab에서 쓰는 화면 하나에 (a) 튜터 모드: 코드 입력, 실행, "힌트" 버튼(누를 때마다 1→2→3단계), 힌트 요청 기록 (b) 컴파일만 모드: 실행 결과만, 힌트 없음. `src/tutor.py`의 `Tutor.start()`·`Session.hint()`를 쓰면 된다. 요구사항: `docs/user_study/protocol.md` 준비물 | 2026-11-13 넘김 |
| 이완석 | **[필수 2] 검사기 보강**: 한국어로 쓴 수정 지시("세미콜론을 추가하세요", "i <= n으로 변경해야 합니다")를 잡는다. 시험 사례: `docs/logs/2026-11-12_integration.md` 문제 1, `results/eval/hint_ablation_rows.json`의 유출 사례. 고친 뒤 시험 사례 50개 재평가(`experiments/eval/hint_ablation_d2.ipynb` 다시 실행) | 2026-11-12 넘김 |
| 이완석 | **[필수 3] 유형별 기본 힌트**: 3단계 후보가 모두 검사에 떨어질 때 낼 힌트. 지금은 `src/tutor.py`의 `DEFAULT_L3` 한 문장뿐. 컴파일 오류 메시지 틀 20개(`experiments/tegcer/other_templates.py`)와 논리 오류 종류별로 | 2026-11-13 넘김 |
| 이완석 | **[필수 4] 퓨샷 예시 확충**: 지금 4개(`src/tutor.py`의 `FEWSHOT`). 시연에서 "7번째 줄에서 선언한"처럼 예시 문장 틀을 따라 한 설명 오류가 나옴. 시험 사례 50개·실험 문제와 겹치지 않게 | 1주차 예정 |
| 김형근 | 실험 문제 4개를 모델 포함 튜터로 돌려 3단계 힌트 확인 (필수 1~4가 끝난 뒤) | — |
| 김형근 | 무료 API 키 발급(비교 평가용), 정확한 제출일·발표일 확인 | — |
| 김형근·이완석 | 3단계 힌트 블라인드 채점 80행 (`results/eval/blind_scoring_sheet.csv`, 각자 채점 후 맞춤) | — |
| 이완석 | "기타" 템플릿 블라인드 채점 40개 (`results/tegcer/other_templates_review_sample.csv`) | — |

참고: `experiments/hint_quality/`의 기존 노트북 3개는 김형근이 만든 실험 기록이다. 힌트 프롬프트는 이완석 담당으로 넘어왔지만, 기록 보존을 위해 기존 노트북은 고치지 않고 새 파일로 이어 간다.

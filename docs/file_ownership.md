# 파일 담당 표

같은 파일을 동시에 고치지 않도록, 작업을 시작하기 전에 여기에 담당 파일을 적는다.
공용 파일(`PROGRESS.md`, `docs/design.md`)은 고치기 직전에 최신 내용을 받아 오고, 고친 뒤 바로 커밋한다.

마지막 갱신: 2026-11-12

| 담당 | 역할 | 파일·폴더 |
|---|---|---|
| 김형근 | 진단·검색 | `experiments/tegcer/`, `results/tegcer/`, `experiments/datasets/`, `results/datasets/`, `experiments/logic/`, `results/logic/`, `experiments/eval/`, `results/eval/`, 분류기·검색 코드 (위치 정해지면 추가) |
| 이완석 | 힌트 생성·검사 | `experiments/test_cases/`, `results/test_cases/`, `docs/logs/*_test_cases.md`, 힌트 프롬프트·검사기 코드 (위치 정해지면 추가) |
| 공용 | — | `PROGRESS.md`, `docs/design.md`, `docs/file_ownership.md`, `README.md`, `src/tutor.py`, `demo/` (전체 연결: 진단·검색 부분은 김형근, 힌트 프롬프트·검사 부분은 이완석이 고친다) |

## 진행 중인 작업
완료된 작업은 `PROGRESS.md` 작업 로그를 본다.

| 담당 | 작업 | 시작 |
|---|---|---|
| 이완석 | 퓨샷 예시 확충 (예정) | — |
| 이완석 | 검사기 보강: 3단계가 한국어로 쓴 수정 지시를 못 잡음 (사례 3개: `docs/logs/2026-11-12_integration.md` 문제 1) | 2026-11-12 넘김 |
| 김형근·이완석 | 3단계 힌트 블라인드 채점 80행 (`results/eval/blind_scoring_sheet.csv`, 각자 채점 후 맞춤) | — |
| 이완석 | "기타" 템플릿 블라인드 채점 40개 (`results/tegcer/other_templates_review_sample.csv`) | — |

참고: `experiments/hint_quality/`의 기존 노트북 3개는 김형근이 만든 실험 기록이다. 힌트 프롬프트는 이완석 담당으로 넘어왔지만, 기록 보존을 위해 기존 노트북은 고치지 않고 새 파일로 이어 간다.

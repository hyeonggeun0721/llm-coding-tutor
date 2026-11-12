# 파일 담당 표

같은 파일을 동시에 고치지 않도록, 작업을 시작하기 전에 여기에 담당 파일을 적는다.
공용 파일(`PROGRESS.md`, `docs/design.md`)은 고치기 직전에 최신 내용을 받아 오고, 고친 뒤 바로 커밋한다.

마지막 갱신: 2026-11-12

| 담당 | 역할 | 파일·폴더 |
|---|---|---|
| 김형근 | 진단·검색 | `experiments/tegcer/`, `results/tegcer/`, 분류기·검색 코드 (위치 정해지면 추가) |
| 이완석 | 힌트 생성·검사 | `experiments/test_cases/`, `results/test_cases/`, `docs/logs/*_test_cases.md`, 힌트 프롬프트·검사기 코드 (위치 정해지면 추가) |
| 공용 | — | `PROGRESS.md`, `docs/design.md`, `docs/file_ownership.md`, `README.md` |

## 진행 중인 작업
| 담당 | 작업 | 시작 |
|---|---|---|
| 이완석 | 시험 사례 50개 구축 (`experiments/test_cases/`) | 2026-11-12 |

참고: `experiments/hint_quality/`의 기존 노트북 3개는 김형근이 만든 실험 기록이다. 힌트 프롬프트는 이완석 담당으로 넘어왔지만, 기록 보존을 위해 기존 노트북은 고치지 않고 새 파일로 이어 간다.

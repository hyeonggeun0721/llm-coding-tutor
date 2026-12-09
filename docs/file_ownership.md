# 파일 담당 표

같은 파일을 동시에 고치지 않도록, 작업을 시작하기 전에 여기에 담당 파일을 적는다.
공용 파일(`PROGRESS.md`, `docs/design.md`)은 고치기 직전에 최신 내용을 받아 오고, 고친 뒤 바로 커밋한다.

마지막 갱신: 2026-11-13

| 담당 | 역할 | 파일·폴더 |
|---|---|---|
| 김형근 | 진단·검색 | `experiments/tegcer/`, `results/tegcer/`, `experiments/datasets/`, `results/datasets/`, `experiments/logic/`, `results/logic/`, `experiments/eval/`, `results/eval/`, `experiments/user_study/`(실험 재료), `experiments/fewshot/`, `results/fewshot/`(개선 2번 사례별 퓨샷), 분류기·검색 코드 (위치 정해지면 추가) |
| 이완석 | 힌트 생성·검사 | `experiments/test_cases/`, `results/test_cases/`, `experiments/hint_checker/`, `results/hint_checker/`, `src/hint_checker.py`, `src/fewshot.py`, `experiments/checker_compare/`, `results/checker_compare/`, `docs/leak_criteria_draft.md`, `src/study_ui.py`, `experiments/study_screen/`, `docs/logs/*_study_screen.md`, `src/default_hints.py`, `experiments/default_hints/`, `results/default_hints/`, `docs/logs/*_default_hints.md`, `docs/logs/*_checker_v5.md`, `docs/logs/*_test_cases.md`, `docs/logs/*_checker_fewshot.md`, `experiments/user_study_analysis/`, `results/user_study/`(후배 실험 웹 기록 분석) |
| 공용 | — | `PROGRESS.md`, `docs/design.md`, `docs/file_ownership.md`, `README.md`, `docs/user_study/`, `src/tutor.py`, `demo/` (전체 연결: 진단·검색 부분은 김형근, 힌트 프롬프트·검사 부분은 이완석이 고친다) |

## 진행 중인 작업
완료된 작업은 `PROGRESS.md` 작업 로그를 본다.

| 담당 | 작업 | 시작 |
|---|---|---|
| 이완석 | **[후배 실험 전 필수 1] 실험용 화면**: Colab에서 쓰는 화면 하나에 (a) 튜터 모드: 코드 입력, 실행, "힌트" 버튼(누를 때마다 1→2→3단계), 힌트 요청 기록 (b) 컴파일만 모드: 실행 결과만, 힌트 없음. `src/tutor.py`의 `Tutor.start()`·`Session.hint()`를 쓰면 된다. 요구사항: `docs/user_study/protocol.md` 준비물 | 2026-11-13 시작 → **화면 완료** (`experiments/study_screen/study_screen.ipynb`, 모델 없이 확인). GPU에서 실제 힌트·대기 시간 확인과 예행연습 남음 |
| 이완석 | **[필수 2] 검사기 보강**: 한국어로 쓴 수정 지시("세미콜론을 추가하세요", "i <= n으로 변경해야 합니다")를 잡는다. 시험 사례: `docs/logs/2026-11-12_integration.md` 문제 1, `results/eval/hint_ablation_rows.json`의 유출 사례. 고친 뒤 시험 사례 50개 재평가(`experiments/eval/hint_ablation_d2.ipynb` 다시 실행) | 2026-11-12 넘김 → **2026-11-13 검사기 v4 완료** (`src/hint_checker.py`, tutor 연결, 개선 1번 이전 시스템 기준 시험 50개 비교 V0~V2: `docs/logs/2026-11-13_checker_fewshot.md`). D3 재평가는 김형근 |
| 이완석 | **[필수 3] 유형별 기본 힌트**: 3단계 후보가 모두 검사에 떨어질 때 낼 힌트. 지금은 `src/tutor.py`의 `DEFAULT_L3` 한 문장뿐. 컴파일 오류 메시지 틀 20개(`experiments/tegcer/other_templates.py`)와 논리 오류 종류별로 | 2026-11-13 넘김 → **2026-11-13 완료** (`src/default_hints.py`, tutor.py `Session._default` 연결, 사람 판정 시트 `results/default_hints/default_hints_review.csv` 남음) |
| 이완석 | **[필수 4] 퓨샷 예시 확충**: 지금 4개(`src/tutor.py`의 `FEWSHOT`). 시연에서 "7번째 줄에서 선언한"처럼 예시 문장 틀을 따라 한 설명 오류가 나옴. 시험 사례 50개·실험 문제와 겹치지 않게 | **마무리** — 고정 8개(V2) 시험 결과 개선 없음, 4개 유지(2026-11-13 팀 합의). 사례별 퓨샷은 개선 2번(김형근) |
| 김형근 | v5 후속: H6 힌트 교체, `other_templates_eval.py` v5로 정리, 저장된 힌트 v5 재채점(`experiments/eval/rescore_v5.py`) | 2026-11-16 |
| 김형근 | 1·2단계 템플릿 엄격 기준 수정 7문장(`experiments/tegcer/other_templates.py`, 이완석 합의), 기타 템플릿 평가에 v4+엄격 규칙 판정 추가 | 2026-11-16 |
| 김형근 | D3 실행 준비: `hint_ablation.py` v3·v4 이중 채점, `hint_ablation_d3.ipynb`에 최신 `tutor.py`·`hint_checker.py` 반영 / 개선 2번 후보 모음에 직접 작성 예시 8개 추가(`experiments/fewshot/`) | 2026-11-13 — 완료 (D3 v4 실행 끝) |
| 김형근 | D3 재실행(검사기 v4 + 질문 보정 + 주석 무시) | 2026-11-13 완료 — `results/eval/hint_ablation_d3v4_compare.md` |
| 이완석 | 개선 2번 D4 평가 Colab 실행 (김형근 GPU 한도 초과로 넘김) — 방법: [docs/handoff_d4_run.md](handoff_d4_run.md), 결과는 `experiments/eval/hint_ablation_d4_run.ipynb`로 커밋 | 2026-11-13 요청 → **실행 완료** (2026-11-13, 이완석 Colab T4, 50개 17분, `ALL_DONE`) |
| 김형근 | 실험 문제 4개를 모델 포함 튜터로 돌려 3단계 힌트 확인 (필수 1~4가 끝난 뒤) | — |
| 김형근 | 정확한 제출일·발표일 확인 | — |
| 이완석 | 검사기 개발용 유출 20개·경계 15개 사람 확인 (`results/hint_checker/dev_review_sheet.csv`) | 2026-11-13 |
| 이완석 | 개선 2번에서 걸러진 후보 힌트 20개 품질 확인 (김형근 준비 후) | — |
| 이완석 | 유출 판정 기준 초안 (`docs/leak_criteria_draft.md`, 김형근 검토 후 design.md 반영) | 2026-11-13 |
| 김형근·이완석 | 3단계 힌트 블라인드 채점 **v2** 80행 (`results/eval/blind_v2_sheet.csv`, 안내 [blind_scoring_v2_guide.md](blind_scoring_v2_guide.md), 엄격 유출 기준). 각자 채점해 `blind_v2_sheet_김형근.csv` / `blind_v2_sheet_이완석.csv`로 저장. v1 채점지는 쓰지 않음 | — |
| 이완석 | "기타" 템플릿 블라인드 채점 40개 (`results/tegcer/other_templates_review_sample.csv`) | — |

참고: `experiments/hint_quality/`의 기존 노트북 3개는 김형근이 만든 실험 기록이다. 힌트 프롬프트는 이완석 담당으로 넘어왔지만, 기록 보존을 위해 기존 노트북은 고치지 않고 새 파일로 이어 간다.

- 2026-11-14 김형근(Claude): 분류기를 clang 18 재학습 모델로 교체하면서 `experiments/study_screen/make_notebook.py`, `study_screen.ipynb`의 모델 폴더 주소만 바꿈(이완석 파일, 다른 부분은 그대로).
- 2026-11-15 김형근(Claude): 엄격 유출 규칙을 `src/strict_leak.py`로 따로 만들어 `tutor.check_hint`에서 v4에 더함(`hint_checker.py`는 손대지 않음, v5로 합칠 때 참고). `experiments/study_screen/make_notebook.py`에 `strict_leak.py` 파일 한 줄과 apt-get update만 추가.
- 2026-11-16 김형근(Claude): 웹 실험 화면 `src/study_web.py`, `src/study_static/`, `experiments/study_screen/test_study_web.py` 새로 만듦(김형근 담당). `study_ui.py`는 손대지 않고 `StudyController`를 그대로 씀. `make_notebook.py`에는 파일 한 줄과 웹 화면 셀만 추가.
- 2026-11-16 김형근(Claude): `study_web.py`에 공개 터널(cloudflared)+비밀 키 추가, 노트북 웹 화면 셀을 `study_web.tunnel`로 바꿈.
- 2026-11-16 김형근(Claude): 실험 화면 비밀번호 로그인·실행 격리 `src/sandbox.py` 새로 만듦. 공용 `src/tutor.py`의 `compile_and_run`에 `SANDBOX` 훅만 추가(기본값 비어 있어 기존 동작 그대로).
- 2026-11-16 김형근(Claude): `src/study_ui.py`(이완석)에서 실행 횟수만 고침 — 힌트 때 자동 실행을 따로 세어(`n_auto`) 요약 줄의 '실행 N회'는 학생이 직접 누른 것만, 종료 기록에 `n_auto_runs` 추가. 다른 부분은 그대로.
- 2026-11-16 김형근(Claude): 선생 힌트 나눠 만들기 — `experiments/distill/make_split_notebook.py`, `make_teacher_hints_ws.ipynb`(이완석 실행용), `docs/handoff_distill_teacher.md`. 이완석이 올릴 결과: `experiments/distill/teacher_ws_day*.ipynb`.
- 2026-11-16 이완석(Claude): 검사기 v5(`src/hint_checker.py`). 공용 `src/tutor.py`에서 김형근의 `STRICT_LEAK` 래퍼를 v5 `check_hint` 호출로 바꾸고, 검사기 사례 3곳에 `task`를 더함. `src/strict_leak.py`(김형근)는 그대로 둠.
- 2026-12-01 김형근(Claude): `study_web.py`에 웹 설문(사전·각 차·마지막) 추가. 같은 날 이완석 점검 결과 반영(김형근 결정 "Claude가 study_web.py") — 연결 끊김 알림, 종료 기록 실패 시 되돌려 다시 보내기, 시작 실패 표시, 새로고침 경고·진행 중 상태 이어 보기(`/api/state`), 시작 전·종료 뒤 실행·힌트 거절(409), 잘못된 참가자·단계 400, 시작 전 종료는 기록 안 함. `test_study_web.py`에 해당 시험 추가. 이완석은 `study_ui.py`(종료 뒤 기록 막기, 시작 전 end 무시)를 고친다.
- 2026-12-04 이완석(Claude): 남은 작업 전체를 이완석이 맡음(이완석 결정). `experiments/final/final_analysis.py`·`build_final_notebook.py`(김형근 작성)에 블라인드 v2 사람 채점(5절)·후배 실험(6절) 추가, `results/user_study/study_logs_anon.jsonl`(시각 지운 익명 기록) 추가.
- 2026-12-07 김형근(Claude): `experiments/final/build_final_notebook.py`에 최종 공지 요구(설치, 실행 환경, 실행 순서, 원본 노트북 지도)와 T4 튜터 시연 절 추가 → 제출용 실행본 `experiments/final/final_results_run3.ipynb`. `final_analysis.py`는 그대로.
- 2026-12-09 김형근(Claude): 빌더가 zip을 넣지 않고 공개 저장소 고정 커밋을 받도록 바꾸고 파일 확인을 SHA-256 목록 해시로 변경 → `final_results_run3.ipynb` T4 재실행본으로 교체.

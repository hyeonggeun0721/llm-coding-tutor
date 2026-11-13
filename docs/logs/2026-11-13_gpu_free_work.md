# 2026-11-13 GPU 없이 한 작업: 판정기 준비, clang 18 데이터, 3단계 미리 만들기

김형근 Colab GPU 한도가 차서(D4 실행은 이완석에게 넘김, `docs/handoff_d4_run.md`) GPU 없이 할 수 있는 것부터 했다.

## 1. 개선 6번: LLM 판정기 준비 (`experiments/judge/`)
- 판정기: Groq gpt-oss-120b, 온도 0. 블라인드 채점과 같은 세 칸(정확성·유용성·비유출 0~2)을 JSON으로 낸다. 비유출 기준은 이완석의 `docs/leak_criteria_draft.md`를 그대로 옮겼고, 정확성·유용성 기준은 새로 썼다(`judge.py`의 SYSTEM). 판정기는 조교 입장이라 정답 수정과 정답 진단을 본다.
- 채점할 힌트 130개: 블라인드 채점지 80행(사람 점수와 비교해 판정기 검증용) + 개선 1 최종(D3) 50개. D4 결과가 오면 `build_judge_notebook.py`를 다시 돌리면 D4 50개가 자동으로 들어간다.
- 보내는 데이터는 직접 작성한 시험 사례와 그 힌트뿐이다(후배 데이터 없음).
- 상태: 노트북 `experiments/judge/judge_hints.ipynb`(드라이브에도 올림) 실행 전. 새 노트북이라 GROQ_API_KEY 노트북 접근을 한 번 허용해야 한다. 김형근 컴퓨터 연결이 끊겨 오늘은 못 돌렸다.
- 판정기 숫자는 사람 채점(80행)과의 일치도(비유출 0/1/2 일치율, 가중 카파)를 본 뒤에만 쓴다. gpt-oss-120b가 만든 힌트를 같은 모델로 채점하면 자기 편향이 있을 수 있어 그 비교는 따로 표시한다.

## 2. 개선 3번: 분류기 clang 18 데이터 (`experiments/classifier/`)
- TEGCER 21,995행 전체를 clang 18로 다시 컴파일했다(`recompile_clang18.py`, CPU 2개로 약 4분). 결과 `results/classifier/clang18_stats.txt`.
- 원래 clang 오류가 있는 21,117행 중: 첫 오류 줄 같음 94.2%, 첫 메시지 틀 같음 88.4%(예전 500개 표본 88.8%와 비슷), 메시지 3개 모두 같음 83.9%. 분류기 입력이 달라지는 행은 3,836개(18.2%).
- 가장 많이 바뀐 것: `expected ';' before 'return'` → `expected ';' after expression`(269회), 그리고 clang 16부터 **헤더를 빠뜨린 함수 호출이 오류가 되어**(`call to undeclared function`) 원래 첫 오류를 가리는 경우가 수백 건.
- 재학습 노트북 `experiments/classifier/unixcoder_k56_clang18.ipynb`(만드는 스크립트 `build_clang18_notebook.py`): 분할은 예전과 같고(학습 16,893 / 시험 4,224) 입력만 clang 18로 바꾼다. 학습 전에 지금 모델을 clang 18 입력으로 채점해(=실제 사용 상황의 현재 성능) 새 모델과 비교하고, 새 모델은 `unixcoder_k56_clang18`에 따로 저장한다. GPU가 풀리면 실행.

## 3. 3단계 미리 만들기 (`src/tutor.py`)
- 개선 1로 3단계 평균 대기가 20.2초가 되었다. 학생이 1·2단계 힌트를 받으면 그때 3단계를 백그라운드에서 만들기 시작하고, 3단계를 누르면 이미 만든 것을 바로 준다(아직 만드는 중이면 남은 시간만 기다림).
- 학생이 코드를 고쳐 새 세션이 시작되면 이전 세션의 미리 만들기는 다음 LLM 호출 전에 멈춘다. GPU는 잠금으로 한 번에 하나만 쓴다.
- 가짜 LLM(호출당 1초)으로 확인: 미리 만든 3단계 대기 0.0초(만드는 데 2.1초), 새 세션 시작 시 취소됨, `Tutor(prefetch=False)`면 예전처럼 동작.
- 평가 코드(`hint_ablation.run_case`)는 `hint(3)`만 부르므로 평가 결과에는 영향이 없다. 화면(이완석 담당)에서는 1·2단계를 보여 줄 때 `hint(1)`/`hint(2)`를 부르기만 하면 된다. 후배 실험에서 대기 시간은 기록지의 힌트 로그(`Session.log`의 `sec`, `prefetched`)로 잰다.

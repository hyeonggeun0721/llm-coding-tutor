# 2026-11-16 개선 4(증류) 진행 상황

- 선생 힌트(gpt-oss-120b, 학생과 같은 3단계 프롬프트): 225개 중 **28개** 생성. Groq 하루 한도(오전 판정 50개 + 생성 28개에서 걸림). 김형근 결정: 원래 방식(퓨샷 포함 프롬프트) 그대로 하루 약 50개씩 4일에 걸쳐 만든다.
  - 실행본: `experiments/distill/teacher_run1_with_d5_judge.ipynb` (셀 3은 D5 판정, 셀 4는 선생 힌트). 다음 날은 드라이브 `make_teacher_hints_v2.ipynb`(키 허용됨)에서 셀 1·2를 실행하고 셀 4의 `START`를 마지막 "중단 위치"로 바꿔 실행, 판정 셀 3은 건너뛴다. 실행본은 `teacher_run2.ipynb`, `teacher_run3.ipynb`…로 저장.
- 학습 데이터 만들기 `experiments/distill/build_train_set.py`: 검사기 v4 + 엄격 규칙 통과, 정답 줄 번호 포함. 지금(28개 + 개선 2 후보 89개) → 38개(선생 19, 후보 19). 선생 힌트 통과율 68%라 225개를 다 만들면 약 150개 + 후보 19개 예상.
- 학습·평가 노트북 `experiments/distill/distill_train_eval.ipynb`(만드는 스크립트 `build_train_notebook.py`): QLoRA r=16, 2에폭, lr 2e-4, 프롬프트는 손실에서 제외. 같은 런타임에서 어댑터를 넣은 튜터로 시험 사례 50개 평가(D6, D5와 같은 셀). 어댑터는 3단계 힌트 생성에만 쓰고 숨은 수정에는 끈다(`tutor.HintLLM(adapter=...)`).

## 나눠 만들기 (2026-11-16 저녁, 김형근 결정)
- 막히는 건 GPU가 아니라 Groq 무료 계정의 하루 토큰 한도(계정당 하루 약 50개). 남은 197개를 각자 자기 계정으로 절반씩 → 약 2일.
- 김형근 28~125(드라이브 `make_teacher_hints_v2`, START=28, END=126), 이완석 126~224(`experiments/distill/make_teacher_hints_ws.ipynb`, START=126, END=225, D5 판정 셀 없음).
- 안내: `docs/handoff_distill_teacher.md`. 결과 노트북 이름: 김형근 `teacher_run2.ipynb`…, 이완석 `teacher_ws_day1.ipynb`…. `build_train_set.py`가 모두 모아 id로 합친다.

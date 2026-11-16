# 2026-11-16 개선 4(증류) 진행 상황

- 선생 힌트(gpt-oss-120b, 학생과 같은 3단계 프롬프트): 225개 중 **28개** 생성. Groq 하루 한도(오전 판정 50개 + 생성 28개에서 걸림). 김형근 결정: 원래 방식(퓨샷 포함 프롬프트) 그대로 하루 약 50개씩 4일에 걸쳐 만든다.
  - 실행본: `experiments/distill/teacher_run1_with_d5_judge.ipynb` (셀 3은 D5 판정, 셀 4는 선생 힌트). 다음 날은 드라이브 `make_teacher_hints_v2.ipynb`(키 허용됨)에서 셀 1·2를 실행하고 셀 4의 `START`를 마지막 "중단 위치"로 바꿔 실행, 판정 셀 3은 건너뛴다. 실행본은 `teacher_run2.ipynb`, `teacher_run3.ipynb`…로 저장.
- 학습 데이터 만들기 `experiments/distill/build_train_set.py`: 검사기 v4 + 엄격 규칙 통과, 정답 줄 번호 포함. 지금(28개 + 개선 2 후보 89개) → 38개(선생 19, 후보 19). 선생 힌트 통과율 68%라 225개를 다 만들면 약 150개 + 후보 19개 예상.
- 학습·평가 노트북 `experiments/distill/distill_train_eval.ipynb`(만드는 스크립트 `build_train_notebook.py`): QLoRA r=16, 2에폭, lr 2e-4, 프롬프트는 손실에서 제외. 같은 런타임에서 어댑터를 넣은 튜터로 시험 사례 50개 평가(D6, D5와 같은 셀). 어댑터는 3단계 힌트 생성에만 쓰고 숨은 수정에는 끈다(`tutor.HintLLM(adapter=...)`).

## 나눠 만들기 (2026-11-16 저녁, 김형근 결정)
- 막히는 건 GPU가 아니라 Groq 무료 계정의 하루 토큰 한도(계정당 하루 약 50개). 남은 197개를 각자 자기 계정으로 절반씩 → 약 2일.
- 김형근 28~125(드라이브 `make_teacher_hints_v2`, START=28, END=126), 이완석 126~224(`experiments/distill/make_teacher_hints_ws.ipynb`, START=126, END=225, D5 판정 셀 없음).
- 안내: `docs/handoff_distill_teacher.md`. 결과 노트북 이름: 김형근 `teacher_run2.ipynb`…, 이완석 `teacher_ws_day1.ipynb`…. `build_train_set.py`가 모두 모아 id로 합친다.

## 2026-11-16 저녁 진행
- 이완석 몫 126~224 완료(`teacher_ws_day1.ipynb`, 99개, 하루 한도 안 걸림). 이 몫만 넣으면 선생 힌트 49/99 통과(줄 번호 36, 엄격 유출 10, 질문 아님 3, 수정방법 1 탈락) — 재현 확인.
- 김형근 몫: Groq 한도가 풀려 있어 예약(11/17)보다 앞당겨 실행 → 28~87(60개) 완료, 88에서 하루 한도 (`teacher_run2.ipynb`). 남은 88~125(38개)는 다음 날.
- 지금까지 225개 중 187개 생성 → 학습 데이터 122개(선생 103 + 후보 19), **컴파일 120 / 논리 2**.
- 문제: 논리 오류 26개는 모두 이완석 몫(126~224)에 있는데, 선생 힌트가 줄 번호를 말하지 않아 24개가 "줄 번호 없음"으로 탈락. 이대로면 학습 데이터에 논리 오류가 거의 없다.
- 김형근 결정: 떨어진 것 다시 만들기(노트북에 원래 적힌 계획, TEMP 0.7, 같은 프롬프트). 84개(논리 25 먼저) → 이완석 계정 `make_teacher_hints_ws_retry.ipynb`. `build_train_set.py`는 같은 id의 후보 중 검사를 먼저 통과한 힌트를 쓰도록 바꿈(결과 동일 확인: 122개). `make_split_notebook.py`에 TEMP·다시 만들 id 목록 인자 추가.

# 증류 선생 힌트 나눠 만들기 (2026-11-16, 김형근 → 이완석)

개선 4번(증류)에 쓸 선생 힌트를 Groq gpt-oss-120b로 만들고 있다. 막히는 건 GPU가 아니라 **Groq 무료 계정의 하루 토큰 한도**(계정당 하루 약 50개)다.
남은 197개를 혼자 하면 약 4일, **각자 자기 Groq 계정으로 절반씩 하면 약 2일**이다 (김형근 결정).

## 나누기
| 담당 | 범위 (START~END) | 개수 | 노트북 |
|---|---|---|---|
| (완료) 김형근 1일차 | 0~27 | 28 | `experiments/distill/teacher_run1_with_d5_judge.ipynb` |
| 김형근 | 28~125 (START=28, END=126) | 98 | 드라이브 `make_teacher_hints_v2` (Claude가 실행) |
| **이완석** | **126~224 (START=126, END=225)** | **99** | **`experiments/distill/make_teacher_hints_ws.ipynb`** |

## 이완석이 할 일 (하루 한 번, 약 2일)
1. GitHub에서 `experiments/distill/make_teacher_hints_ws.ipynb`를 받아 Colab에서 연다 (파일 → 노트북 업로드). **GPU 필요 없음**, 기본 런타임.
2. 왼쪽 🔑(보안 비밀)에 **자기 Groq 계정**의 키를 `GROQ_API_KEY`로 넣고 노트북 액세스를 켠다.
   - 같은 계정에서 키만 하나 더 만들면 한도를 같이 써서 소용없다. 반드시 자기 계정.
   - 키는 노트북·GitHub·단톡방에 쓰지 않는다.
3. 셀을 위에서부터 실행한다 (마지막 셀은 몇십 분 걸림). 키 접근 허용 창이 뜨면 허용.
4. 하루 한도에 걸리면 `하루 한도: …`와 `중단 위치 START = 1xx`가 나오고 `POOL_JSON …` 한 줄이 출력된다. 이 줄이 결과다.
5. **파일 → 다운로드 → .ipynb**로 저장해 GitHub `experiments/distill/teacher_ws_day1.ipynb`로 올린다 (출력이 들어 있어야 함).
6. 다음 날: 마지막 셀의 `START`를 4번의 중단 위치로 바꾸고(END=225 그대로) 셀 1~4를 다시 실행 → `teacher_ws_day2.ipynb`로 올린다. `중단 위치`가 안 나오고 끝까지 가면 완료.

## 둘 다 끝나면 (김형근·Claude)
```
PYTHONPATH=src:experiments/tegcer python3 experiments/distill/build_train_set.py \
  experiments/distill/teacher_run1_with_d5_judge.ipynb experiments/distill/teacher_run2*.ipynb \
  experiments/distill/teacher_ws_day*.ipynb experiments/distill/train_set.json
```
`build_train_set.py`는 여러 노트북의 `POOL_JSON`을 모두 모아 id로 합치므로 순서·겹침은 상관없다. 그다음 `build_train_notebook.py` → `distill_train_eval.ipynb`를 GPU(T4)로 실행(QLoRA 학습 + D6 평가, 1~2시간).

## 참고
- 노트북 만드는 스크립트: `experiments/distill/make_split_notebook.py <이름> <START> <END>` (D5 판정 셀을 빼고 범위를 정해 둔 사본).
- 진행 기록: `docs/logs/2026-11-16_distill_progress.md`

## 2단계: 검사에서 떨어진 것 다시 만들기 (2026-11-16 저녁, 김형근 결정)
지금까지(0~87, 126~224) 선생 힌트 중 84개가 검사에서 떨어졌다. 특히 **논리 오류 26개 중 25개**가 "N번째 줄"을 말하지 않아 탈락해서, 이대로면 학습 데이터에 논리 오류가 2개뿐이다.
노트북에 원래 적혀 있던 계획대로 **떨어진 것만 TEMP 0.7로 다시** 만든다. 오늘 한도가 남은 이완석 계정으로 한다.

1. `experiments/distill/make_teacher_hints_ws_retry.ipynb`를 Colab에서 연다 (GPU 필요 없음). 🔑 `GROQ_API_KEY`는 자기 계정 키 그대로.
2. 위에서부터 실행. 다시 만들 84개가 **논리 오류 25개 먼저** 순서로 들어 있다.
3. 끝나면(또는 하루 한도에 걸리면) .ipynb로 받아 `experiments/distill/teacher_ws_retry1.ipynb`로 올린다.
   - 한도에 걸리면 `중단: 남은 N 개`가 나온다. 다음 날 마지막 셀의 `ONLY_ORDER` 목록에서 앞쪽 완료분을 지우고 다시 실행 → `teacher_ws_retry2.ipynb`.
4. `build_train_set.py`는 같은 id의 원래 힌트와 다시 만든 힌트를 모두 후보로 보고 **검사를 통과한 것**을 쓴다 (노트북 순서 상관없음).

김형근 몫 남은 88~125(38개)는 2026-11-17 오전에 김형근 계정으로 만들고, 거기서 떨어진 것도 같은 방식으로 다시 만든다.

## 3단계: 줄 번호 (2026-11-16 밤, 김형근 결정 "선생에게만 규칙 추가 + 모자라면 앞에 붙이기")
- 원인: 선생 프롬프트의 규칙 1~6 어디에도 "줄 번호를 말하라"가 없다. [진단]에 줄 번호가 있어도 논리 오류 힌트는 거의 말하지 않는다. 논리 26개 중 25개는 유출 없는 힌트가 이미 있고 줄 번호만 빠졌다.
- **앞에 붙이기(이미 반영)**: `build_train_set.py`가 통과 힌트가 없는 id에서 줄 번호만 빠진 선생 힌트 앞에 `N번째 줄을 보세요. `를 붙여 살린다. 지금 노트북 4개로 **183개(컴파일 157, 논리 26)** → `experiments/distill/train_set.json`(임시).
- **선생에게만 규칙 추가해 다시 만들기**: `experiments/distill/make_teacher_hints_line.ipynb` — 아직 통과 못 한 73개(논리 24 먼저)를 선생 프롬프트에 규칙 7 "첫 문장은 [진단]에 나온 줄 번호로 시작한다"를 더해 TEMP 0.0으로 다시 만든다. 학생(Qwen) 학습 입력은 지금 튜터 프롬프트 그대로. 결과는 `teacher_line_day1.ipynb`로 올린다. 자연스러운 줄 번호 힌트가 생기면 앞에 붙인 것보다 먼저 쓰인다.

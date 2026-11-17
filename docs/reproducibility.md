# 재현성 정리 (2026-11-17, 교수님 공지: 실행 완료 노트북은 다시 실행해도 같은 결과)

## 결과가 만들어지는 방식 네 가지
| 종류 | 해당 결과 | 다시 실행하면 | 처리 |
|---|---|---|---|
| CPU 계산 | 검사기 채점(v3·v4·v5), 줄 번호, McNemar, 판정기 점수 집계, 템플릿 평가 | 항상 같음 | `experiments/final/final_results.ipynb`에서 다시 계산 |
| GPU 생성 (Qwen 7B 4비트) | 시험 사례 50개 힌트 A~E, D1~D6, D5r, 실험 문제 확인 | 탐욕 생성이라 거의 같음. 숨은 수정 후보(sample)는 seed=후보 번호로 고정. 4비트 GPU 연산 순서 때문에 드물게 한두 글자 다를 수 있음 | 실행 당시 저장본(`results/eval/*_rows.json`, `results/distill/*_rows.json`)을 씀 |
| 외부 API (Groq gpt-oss-120b, Gemini) | 대형 모델 비교 G0·GB, LLM 판정기, 증류 선생 힌트, 퓨샷 후보 힌트 | 서버·모델 갱신·하루 한도에 따라 달라짐 | 실행 당시 출력이 든 노트북을 GitHub에 두고 저장본을 씀 |
| GPU 학습 | 분류기·검색 UniXcoder(seed 0 고정), 증류 QLoRA(2026-11-17부터 seed 0 고정) | seed는 고정, GPU 역전파 더하기 순서 때문에 소수점 아래가 조금 다를 수 있음 | 학습된 모델·어댑터를 저장해 두고 평가는 그것으로 |

## 제출용 노트북
- `experiments/final/final_results.ipynb` (만드는 스크립트 `experiments/final/build_final_notebook.py`, 계산 `experiments/final/final_analysis.py`)
- 저장된 결과 파일과 채점 코드를 zip으로 노트북 안에 넣었다. Colab 기본 런타임(CPU)에서 모두 실행하면 GPU·API·저장소 접근 없이 보고서 표를 다시 계산한다.
- 확인(2026-11-17): 빈 폴더 두 곳에서 각각 실행 → 출력 글자 하나까지 같음, 저장소에서 스크립트를 직접 돌린 출력과도 같음. v5 재채점 숫자(D3 14, D4 15, D5 4)가 `results/eval/v5_rescore.md`와 같음.
- 시험 사례 50개 힌트는 모두 최종 검사기(v5 + 과제 문장 인용 예외) 하나로 다시 채점한다. 실행 당시 기준(v3·v4)으로 보고했던 숫자와 다를 수 있으니 보고서에는 어느 기준인지 밝힌다.
- 판정기 결과가 새로 생기면(`results/judge/judge_scores_d6_d5r.json`) 빌더를 다시 돌리면 자동으로 들어간다.

## 아직 정할 것
- 증류 어댑터: 지금 D6 어댑터는 seed 고정 전에 학습했다. seed를 넣고 다시 학습할지, 어댑터 파일을 어디에 둘지(드라이브 / GitHub. r=16, 7개 층이라 약 80~160MB로 GitHub 한 파일 한도 100MB에 걸릴 수 있음).
- 후배 실험 결과(11/30)가 생기면 같은 노트북에 분석 칸을 추가한다.

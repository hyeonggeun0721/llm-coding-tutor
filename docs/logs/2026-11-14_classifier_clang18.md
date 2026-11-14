# 2026-11-14 개선 3: 분류기를 clang 18 메시지로 다시 학습

실행: 김형근 Colab T4(`experiments/classifier/unixcoder_k56_clang18_run.ipynb`, 결과 `results/classifier/clang18_retrain.txt`). 학습 약 6분.
분할은 예전과 같고(학습 16,893 / 시험 4,224, random_state=0), 입력만 clang 18 메시지로 바꿨다(입력이 달라진 행 3,836개 = 18.2%).

## 분류기 (시험 4,224개, 확신 0.8 이상일 때)
| 모델 | 입력 | 맞는 구체적 진단 | 틀린 구체적 진단 |
|---|---|---|---|
| 지금 모델 (unixcoder_k56) | 예전 clang 메시지 (학습 때와 같음) | 40.1% | 4.4% |
| 지금 모델 | **clang 18 메시지 (실제 사용 상황)** | 36.2% | 5.6% |
| 새 모델 (unixcoder_k56_clang18) | clang 18 메시지 | **38.7%** | **4.7%** |

- 지금 튜터는 실행 때 clang 18 메시지를 받으므로 실제 성능은 보고했던 40.1% / 4.4%가 아니라 36.2% / 5.6%였다.
- 새 모델은 실제 사용 상황에서 맞는 진단 +2.5%p, 틀린 진단 -0.9%p. 예전 입력 기준 성능까지는 못 돌아왔다(clang 18에서는 헤더를 빠뜨린 함수 호출이 오류가 되어 원래 오류를 가리는 경우 등 입력 자체가 더 어려움).
- 사례별 결과를 저장하지 않아 두 모델의 짝지은 검정(McNemar)은 못 했다. 4,224개에서 2.5%p 차이는 약 105개 사례다.

## 유사 사례 검색 + 분류기 합 (새 모델, clang 18 입력)
| | top1 | top3 |
|---|---|---|
| TF-IDF | 40.6% | 54.0% |
| UniXcoder 원본 | 42.7% | 55.8% |
| UniXcoder 미세 튜닝 (새 모델) | 55.1% | 65.7% |

분류기가 맞히거나 검색 1위가 같은 유형인 비율 57.1%(예전 모델·예전 입력 59.1%). 지금 모델을 clang 18 입력으로 검색한 수치는 재지 않았다.

## 저장
새 모델과 검색 색인: 김형근 드라이브 `MyDrive/llm-coding-tutor/models/unixcoder_k56_clang18`. 2026-11-14 김형근 결정으로 **새 모델로 교체**했다. 폴더를 링크 공유(보기)하고, 앞으로 쓰는 노트북의 모델 주소를 바꿨다:
`experiments/study_screen/make_notebook.py`·`study_screen.ipynb`(후배 실험 화면, 이완석 파일), `demo/tutor_demo.ipynb`.
받는 폴더 이름은 그대로 `unixcoder_k56`이라 `tutor.py`는 바꿀 것이 없다. 이미 실행한 평가 노트북(D2·D3·D4 등)과 검사기 비교 노트북은 실행 기록이라 예전 주소를 그대로 둔다.
새 모델 폴더: https://drive.google.com/drive/folders/1sFf5vKVqLazeNmdxtbACi3b7csBclQV8 (예전: 1g7RHLNSF2OOnlfrVnmUsaZxquIsumVzM)

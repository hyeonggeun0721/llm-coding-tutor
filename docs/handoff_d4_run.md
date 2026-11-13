# 이완석 님께: 개선 2번 D4 평가 실행 부탁 (2026-11-13)

김형근 계정의 오늘 무료 GPU 사용량이 다 차서, D4 평가를 이완석 님 Colab 계정으로 돌려 주세요. 약 30분(모델 불러오기 8분 + 사례 50개 약 20분) 걸립니다.

## 무엇을 돌리나
- 노트북: `experiments/eval/hint_ablation_d4.ipynb` (필요한 코드·데이터가 모두 셀 안에 들어 있음, 비밀 키 필요 없음)
- 내용: 개선 1 최종(숨은 수정 검증 + 검사기 v4)에 **사례별 퓨샷**을 더한 시스템(D4)으로 시험 사례 50개의 3단계 힌트를 만들고 v3·v4로 채점.
- 퓨샷 후보 97개(`results/fewshot/pool.json`): Groq gpt-oss-120b가 만든 TEGCER·C-Pack 힌트 중 정답 수정을 아는 검사기 v4를 통과한 89개 + 직접 작성 8개.
- **주의:** 직접 작성 8개(H1~H8)는 시험 사례와 코드가 83~96% 같아서, 평가에서는 시험 사례와 80% 이상 같은 후보를 그 사례에서 뺍니다(`fewshot_dedup=0.8`). 그대로 두면 정답을 미리 보여 주는 셈이라 점수가 부풀려집니다.

## 순서
1. 저장소에서 `experiments/eval/hint_ablation_d4.ipynb`를 내려받아 Colab에 올린다(파일 → 노트북 업로드).
2. 런타임 → 런타임 유형 변경 → **T4 GPU**.
3. 런타임 → **모두 실행**. 마지막 셀 끝에 `ALL_DONE`이 나오면 끝.
4. 파일 → 다운로드 → .ipynb 로 받아서 **`experiments/eval/hint_ablation_d4_run.ipynb`** 이름으로 커밋·푸시. (출력이 들어 있어야 함)
5. 담당 표(`docs/file_ownership.md`)의 D4 줄에 "실행 완료"라고 적어 주세요.

분석은 김형근 쪽에서 `experiments/eval/analyze_d4.py`로 바로 합니다.

## 지금 상황 한눈에 (2026-11-13 기준)
- 개선 1 최종 결과: [docs/logs/2026-11-13_verified_repair.md](logs/2026-11-13_verified_repair.md), 표 `results/eval/hint_ablation_d3v4_compare.md`. 이전 시스템 대비 v4 통과 39 → 49, v4 유출 9 → 1, 정답 줄 40 → 45.
- 개선 2 준비물: 고르기 코드 `src/tutor.py`의 `FewshotSelector`, 후보 생성 `experiments/fewshot/make_pool_hints.ipynb`(실행본 `make_pool_hints_run1.ipynb`), 거르기 `experiments/fewshot/filter_pool.py`.
- D4 실행이 끝나면 다음 순서(김형근): D4 분석·로그 → 개선 6(LLM 판정기, 블라인드 채점 80행이 필요) → 개선 3(분류기 재학습) → 개선 4(증류 미세 튜닝).
- 아직 남은 사람 작업: 블라인드 채점 80행(`results/eval/blind_scoring_sheet.csv`, 김형근·이완석 각자), "기타" 템플릿 40행(`results/tegcer/other_templates_review_sample.csv`, 이완석), 직접 작성 예시 H1~H8 확인(이완석).
- 막히면: 전체 진행표 [PROGRESS.md](../PROGRESS.md), 담당 표 [file_ownership.md](file_ownership.md).

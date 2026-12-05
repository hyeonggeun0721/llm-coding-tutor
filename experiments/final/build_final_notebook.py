"""제출용 '결과 다시 계산' 노트북 만들기 (2026-11-17, 교수님 공지: 다시 실행해도 같은 결과).
저장된 결과 파일과 채점 코드를 노트북 안에 zip으로 넣는다. Colab 기본 런타임(CPU)에서 '모두 실행'하면
GPU·API·인터넷(저장소 접근) 없이 final_analysis.py가 보고서 표를 다시 계산한다.
사용법: python3 experiments/final/build_final_notebook.py experiments/final/final_results.ipynb"""
import base64, hashlib, io, json, os, sys, zipfile

FILES = [
    "src/hint_checker.py", "experiments/hint_quality/checker_v3.py", "experiments/final/final_analysis.py",
    "results/test_cases/test_cases_v1.json",
    "results/eval/hint_ablation_rows.json", "results/eval/hint_ablation_d2_rows.json", "results/eval/hint_ablation_d3v4_rows.json",
    "results/eval/hint_ablation_d4_rows.json", "results/eval/hint_ablation_d5_rows.json", "results/eval/api_compare_rows.json",
    "results/distill/d5r_rows.json", "results/distill/d6_rows.json",
    "results/judge/judge_scores.json", "results/judge/judge_scores_d5.json", "results/judge/judge_scores_d6_d5r.json",
    "results/classifier/clang18_retrain.txt", "results/logic/localization_analysis.txt",
    # 2026-12-04 이완석: 블라인드 v2 사람 채점, 후배 실험(익명 기록)
    "results/eval/blind_v2_key.json", "results/eval/blind_v2_sheet_김형근.csv", "results/eval/blind_v2_sheet_이완석_직접.csv",
    "results/user_study/study_logs_anon.jsonl", "experiments/user_study/assignment.csv",
    "experiments/user_study_analysis/analyze_web_logs.py",
    "results/tegcer/other_templates_review_scored.csv",
]
FILES = [f for f in FILES if os.path.exists(f)]  # 증류 판정 저장본은 생긴 뒤에만 들어간다

buf = io.BytesIO()
with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
    for f in sorted(FILES):
        info = zipfile.ZipInfo(f, date_time=(2026, 1, 1, 0, 0, 0))  # 날짜를 고정해 같은 파일이면 같은 zip
        info.compress_type = zipfile.ZIP_DEFLATED
        z.writestr(info, open(f, "rb").read())
raw = buf.getvalue()
blob, digest = base64.b64encode(raw).decode(), hashlib.sha256(raw).hexdigest()

src = lambda s: s.splitlines(keepends=True)
md = lambda s: {"cell_type": "markdown", "metadata": {}, "source": src(s)}
code = lambda s: {"cell_type": "code", "metadata": {}, "execution_count": None, "outputs": [], "source": src(s)}
listing = "\n".join(f"- `{f}`" for f in sorted(FILES))
cells = [
    md("# 결과 다시 계산 (데이터마이닝 텀프로젝트, C 힌트 튜터)\n\n"
       "이 노트북은 **GPU·API 없이** 저장된 결과만으로 보고서의 표와 검정을 다시 계산한다. 무작위 요소가 없어 몇 번을 실행해도 출력이 같다. "
       "런타임: 기본(CPU), '모두 실행'.\n\n"
       "## 무엇을 다시 계산하고 무엇을 불러오는가\n"
       "| 단계 | 이 노트북에서 | 원래 만든 곳 |\n|---|---|---|\n"
       "| 힌트 채점(검사기 v3, 최종 v5), 줄 번호, 코드 단어, McNemar 검정 | **다시 계산** | — |\n"
       "| 시험 사례 50개 힌트(Qwen2.5-Coder 7B, 탐욕 생성·후보는 seed 고정) | 저장본 불러옴 | `experiments/eval/hint_ablation_*.ipynb`, `experiments/distill/distill_train_eval_run1.ipynb` (T4 GPU) |\n"
       "| 대형 모델 힌트, LLM 판정기 점수, 증류 선생 힌트 (Groq gpt-oss-120b) | 저장본 불러옴 | `experiments/eval/groq_compare.ipynb`, `experiments/judge/*.ipynb`, `experiments/distill/teacher_*.ipynb` |\n"
       "| 분류기·검색(UniXcoder 학습), 논리 오류 위치 찾기 | 저장된 출력 불러옴 | `experiments/classifier/unixcoder_k56_clang18_run.ipynb`, `experiments/logic/logic_localization.ipynb` |\n"
       "| 블라인드 v2 사람 채점(두 사람 직접 채점) 일치도·조건 비교, 후배 실험 10명 검정, 기타 오류 템플릿 40개 사람 채점 | **다시 계산** (채점지·익명 기록에서) | `results/eval/blind_v2_sheet_*.csv`, `experiments/study_screen/study_screen.ipynb` 웹 기록 |\n\n"
       "외부 API 결과는 그날 서버·한도에 따라 다시 만들면 달라질 수 있어 실행 당시 저장본을 쓴다. "
       f"넣은 파일 {len(FILES)}개 (zip SHA-256 `{digest}`):\n{listing}\n"),
    code("# 저장된 결과와 채점 코드를 푼다 (내용은 저장소의 같은 경로 파일과 같다)\n"
         "import base64, hashlib, io, zipfile, os, sys\n"
         f"RAW = base64.b64decode('{blob}')\n"
         "print('SHA-256', hashlib.sha256(RAW).hexdigest())\n"
         "os.makedirs('project', exist_ok=True)\n"
         "zipfile.ZipFile(io.BytesIO(RAW)).extractall('project')\n"
         "sys.path[:0] = ['project/src', 'project/experiments/hint_quality']\n"
         "print(sorted(zipfile.ZipFile(io.BytesIO(RAW)).namelist()))\n"),
    code("# 보고서 표 다시 계산\n"
         "import runpy\n"
         "sys.argv = ['final_analysis.py', 'project']\n"
         "_ = runpy.run_path('project/experiments/final/final_analysis.py', run_name='__main__')\n"),
]
nb = {"cells": cells, "metadata": {"colab": {"provenance": []}, "kernelspec": {"display_name": "Python 3", "name": "python3"},
                                   "language_info": {"name": "python"}}, "nbformat": 4, "nbformat_minor": 0}
json.dump(nb, open(sys.argv[1], "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(f"파일 {len(FILES)}개, zip {len(raw) // 1024}KB, SHA-256 {digest} → {sys.argv[1]}")

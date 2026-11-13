# Colab 비교 노트북을 저장소 파일로부터 만든다 (작성: 이완석, 2026-11-13)
# 파일을 고친 뒤 이 스크립트를 다시 돌리면 노트북 안의 %%writefile 셀이 최신 내용으로 바뀐다.
# 사용: python3 experiments/checker_compare/make_notebook.py → experiments/checker_compare/checker_fewshot_compare.ipynb
import json, os
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
FILES = [("other_templates.py", "experiments/tegcer/other_templates.py"),
         ("checker_v3.py", "experiments/hint_quality/checker_v3.py"),
         ("hint_checker.py", "src/hint_checker.py"),
         ("tutor.py", "src/tutor.py"),
         ("fewshot.py", "src/fewshot.py"),
         ("compare_l3.py", "experiments/checker_compare/compare_l3.py"),
         ("test_cases_v1.json", "results/test_cases/test_cases_v1.json")]
md = lambda t: {"cell_type": "markdown", "metadata": {}, "source": t}
code = lambda t: {"cell_type": "code", "metadata": {}, "execution_count": None, "outputs": [], "source": t}
cells = [md(
    "# 3단계 힌트 전후 비교: 검사기 v3→v4, 퓨샷 v1→v2 (데이터마이닝 텀프로젝트, 이완석)\n\n"
    "시험 사례 50개에서 실제 시스템의 3단계 힌트를 세 조건으로 만든다.\n"
    "- **V0 기존**: 검사기 v3 + 퓨샷 4개 (실행 당시 main)\n- **V1**: 검사기 v4 + 퓨샷 4개\n- **V2**: 검사기 v4 + 퓨샷 8개\n\n"
    "**실행 방법**: 런타임 > 런타임 유형 변경 > **T4 GPU** → 런타임 > **모두 실행**. 모델 받기 5-8분, 비교 실행 30-40분 예상.\n"
    "끝나면 마지막 셀이 `fewshot_compare_rows.json`을 내려받는다. 이 파일을 Claude 대화에 올리면 분석한다.\n\n"
    "이 노트북은 `experiments/checker_compare/make_notebook.py`가 저장소 파일로 만든다. 셀을 직접 고치지 말 것."),
    code("# 준비: clang, 라이브러리, TEGCER 데이터(검색 사례 원문), 학습해 둔 UniXcoder 분류기·검색 색인(링크 공유 폴더)\n"
         "!apt-get -qq install -y clang > /dev/null && clang --version | head -1\n"
         "!pip -q install -U bitsandbytes accelerate gdown\n"
         "!git clone -q --depth 1 https://github.com/umairzahmed/tegcer.git tegcer && unzip -o -q tegcer/data/input/dataset.zip -d tegcer/data/input/\n"
         "!gdown -q --folder https://drive.google.com/drive/folders/1g7RHLNSF2OOnlfrVnmUsaZxquIsumVzM -O unixcoder_k56\n"
         "!ls unixcoder_k56\n")]
for name, path in FILES:
    cells.append(code(f"%%writefile {name}\n" + open(os.path.join(ROOT, path), encoding="utf-8").read()))
cells += [
    code("import sys, torch; sys.path.insert(0, '.')\n"
         "assert torch.cuda.is_available(), 'GPU 런타임이 아닙니다. 런타임 > 런타임 유형 변경 > T4 GPU'\n"
         "import tutor, compare_l3\n"
         "T = tutor.Tutor(model_dir='unixcoder_k56', tegcer_csv='tegcer/data/input/dataset.csv')\n"),
    code("import json, time\n"
         "TCS = json.load(open('test_cases_v1.json', encoding='utf-8'))['cases']\n"
         "ROWS = []\nt0 = time.time()\n"
         "for k, tc in enumerate(TCS):\n"
         "    rows = compare_l3.run_case(T, tc)\n    ROWS += rows\n"
         "    print(f\"{k + 1}/{len(TCS)} ({time.time() - t0:.0f}초) {tc['id']} | \" + \" \".join(\n"
         "        f\"{r['cond']}:{'유출' if r['leak_v4'] else ('기본' if r['default_hint'] else '통과' if r['pass_v4'] else 'X')}\" for r in rows))\n"
         "    json.dump(ROWS, open('fewshot_compare_rows.json', 'w', encoding='utf-8'), ensure_ascii=False)  # 중간 저장\n"
         "print('SUMMARY_START')\nprint(compare_l3.summary(ROWS))\nprint('SUMMARY_END')\nprint('ALL_DONE')\n"),
    code("# 결과 파일 내려받기 (Claude 대화에 올리기)\nfrom google.colab import files\nfiles.download('fewshot_compare_rows.json')\n"),
]
nb = {"cells": cells, "metadata": {"accelerator": "GPU", "colab": {"gpuType": "T4"}, "kernelspec": {"name": "python3", "display_name": "Python 3"},
                                   "language_info": {"name": "python"}}, "nbformat": 4, "nbformat_minor": 0}
for c in nb["cells"]:
    c["source"] = c["source"].splitlines(keepends=True)
json.dump(nb, open(os.path.join(ROOT, "experiments/checker_compare/checker_fewshot_compare.ipynb"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("cells", len(cells))

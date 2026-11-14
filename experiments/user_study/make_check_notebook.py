"""실험 문제 4개 튜터 확인 노트북(check_problems_tutor.ipynb) 만들기. 후배 실험 화면 노트북의 준비 셀을 그대로 쓴다.
사용법: python3 experiments/study_screen/make_notebook.py && python3 experiments/user_study/make_check_notebook.py"""
import json
base = json.load(open("experiments/study_screen/study_screen.ipynb", encoding="utf-8"))
src = lambda t: t.splitlines(keepends=True)
code = lambda t: {"cell_type": "code", "metadata": {}, "execution_count": None, "outputs": [], "source": src(t)}
keep = [c for c in base["cells"][1:] if not any(k in "".join(c["source"]) for k in ("study_ui", "assignment.csv", "custom_widget", "files.download"))]
cells = [{"cell_type": "markdown", "metadata": {}, "source": src(
    "# 실험 문제 4개를 실제 튜터로 확인 (김형근, 실험 전 확인 목록)\n\n후배 실험 화면과 같은 준비(분류기 clang 18 모델, 숨은 수정, 고정 퓨샷)로 "
    "문제 상태 6개의 1~3단계 힌트를 만들고, 학생처럼 각 단계를 15초씩 읽는다고 보고 3단계 대기 시간을 잰다. 런타임: T4 GPU, 모두 실행.")}]
cells += keep
cells.append(code("%%writefile check_problems_tutor.py\n" + open("experiments/user_study/check_problems_tutor.py", encoding="utf-8").read()))
cells.append(code("import sys; sys.path.insert(0, '.')\nimport tutor, check_problems_tutor as C\n"
                  "T = tutor.Tutor(model_dir='unixcoder_k56', tegcer_csv='tegcer/data/input/dataset.csv', load_models=True, use_repair=True)\n"
                  "rows = C.run(T)\nprint('ALL_DONE')\n"))
nb = dict(base, cells=cells)
json.dump(nb, open("experiments/user_study/check_problems_tutor.ipynb", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print([ "".join(c["source"])[:40].replace("\n", " ") for c in cells])

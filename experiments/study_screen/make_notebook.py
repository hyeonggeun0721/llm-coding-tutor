# 후배 실험용 Colab 화면 노트북을 저장소 파일로 만든다 (작성: 이완석, 2026-11-13)
# 사용: python3 experiments/study_screen/make_notebook.py → experiments/study_screen/study_screen.ipynb
# 파일(tutor.py 등)이 바뀌면 다시 돌려 노트북 안의 %%writefile 셀을 최신으로 맞춘다.
import json, os
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
FILES = [("other_templates.py", "experiments/tegcer/other_templates.py"),
         ("hint_checker.py", "src/hint_checker.py"),
         ("strict_leak.py", "src/strict_leak.py"),  # 2026-11-15 엄격 유출 규칙 (tutor.py가 불러옴)
         ("default_hints.py", "src/default_hints.py"),
         ("tutor.py", "src/tutor.py"),
         ("problems.py", "experiments/user_study/problems.py"),
         ("study_ui.py", "src/study_ui.py"),
         ("sandbox.py", "src/sandbox.py"),  # 2026-11-16 학생 코드 실행 격리 (김형근)
         ("study_web.py", "src/study_web.py"),  # 2026-11-16 웹 실험 화면 (김형근)
         ("assignment.csv", "experiments/user_study/assignment.csv")]
md = lambda t: {"cell_type": "markdown", "metadata": {}, "source": t}
code = lambda t: {"cell_type": "code", "metadata": {}, "execution_count": None, "outputs": [], "source": t}
cells = [
    md("# 후배 실험용 화면 (데이터마이닝 텀프로젝트, 이완석)\n\n"
       "진행 대본: `docs/user_study/protocol.md`. 이 노트북은 `experiments/study_screen/make_notebook.py`가 저장소 파일로 만든다. 셀을 직접 고치지 말 것.\n\n"
       "**실험 전 (시작 10분 전)**\n"
       "1. 런타임 > 런타임 유형 변경 > **T4 GPU**\n"
       "2. 런타임 > **모두 실행**. 모델 불러오기에 5-8분 걸린다. 세션 사이에 런타임을 끊지 않는다.\n\n"
       "**실험 중**\n"
       "- 진행자 칸에서 참가자와 단계를 고르면 문제와 모드(튜터 / 컴파일만)가 배정표대로 정해진다. **시작**을 누르면 버그 코드가 들어가고 시간이 잰다.\n"
       "- 튜터 모드만 **힌트** 버튼이 보인다. 누를 때마다 1→2→3단계. 학생이 코드를 고쳐 오류가 바뀌면 다시 1단계부터.\n"
       "- 단계가 끝나면 **종료·기록**을 누르고, 화면에 나온 요약을 기록지(`record_sheet.csv`)에 옮긴다.\n\n"
       "**실험 후**: 마지막 셀로 기록(`study_logs/*.jsonl`)을 내려받는다. 이름·학번은 기록하지 않고 참가자 번호만 쓴다."),
    code("# 설정: 화면만 시험할 때는 LOAD_MODELS=False (GPU 없이 1·2단계와 기본 3단계 힌트만 나온다)\n"
         "LOAD_MODELS = True\nUSE_REPAIR = True      # 숨은 수정(개선 1번). 진행자 칸에서도 켜고 끌 수 있다\n"
         "FEWSHOT_POOL = None    # 개선 2번 후보 모음 json 경로. None이면 고정 퓨샷 4개\n"),
    code("# 준비: clang, 라이브러리, (모델을 쓸 때) TEGCER 데이터와 학습해 둔 분류기·검색 색인\n"
         "!apt-get -qq update > /dev/null; apt-get -qq install -y clang > /dev/null && clang --version | head -1\n"
         "if LOAD_MODELS:\n"
         "    !pip -q install -U bitsandbytes accelerate gdown\n"
         "    !git clone -q --depth 1 https://github.com/umairzahmed/tegcer.git tegcer && unzip -o -q tegcer/data/input/dataset.zip -d tegcer/data/input/\n"
         "    !gdown -q --folder https://drive.google.com/drive/folders/1sFf5vKVqLazeNmdxtbACi3b7csBclQV8 -O unixcoder_k56\n")]
for name, path in FILES:
    cells.append(code(f"%%writefile {name}\n" + open(os.path.join(ROOT, path), encoding="utf-8").read()))
cells += [
    code("import sys; sys.path.insert(0, '.')\n"
         "import tutor, study_ui\nfrom problems import PROBLEMS\n"
         "if LOAD_MODELS:\n"
         "    import torch; assert torch.cuda.is_available(), 'GPU 런타임이 아닙니다. 런타임 > 런타임 유형 변경 > T4 GPU'\n"
         "T = tutor.Tutor(model_dir='unixcoder_k56', tegcer_csv='tegcer/data/input/dataset.csv', load_models=LOAD_MODELS,\n"
         "                use_repair=USE_REPAIR, fewshot_pool=FEWSHOT_POOL)\n"
         "ctrl = study_ui.StudyController(T, PROBLEMS, log_dir='study_logs')\n"
         "ASSIGN = study_ui.read_assignment('assignment.csv')\nprint('준비 완료, 참가자', len(ASSIGN), '명')\n"),
    code("# 실험 화면 (웹, 백준 형식 — 김형근 2026-11-16). 나오는 https://…trycloudflare.com 주소를 진행자 크롬에서 열고 비밀번호를 넣는다.\n"
         "# 비밀번호는 왼쪽 🔑(보안 비밀)에 이름 STUDY_PASSWORD로 미리 넣어 둔다(8자 이상, 노트북 접근 허용 켜기). 없으면 입력 칸이 뜬다.\n"
         "# 공개 임시 주소(Cloudflare 무료 터널) + 비밀번호(5번 틀리면 잠김) + 학생 코드 실행 격리. 실험할 때만 켜고, 끝나면 study_web.stop_tunnel()\n"
         "import study_web\nURL = study_web.tunnel(ctrl, ASSIGN)\n"),
    code("# (예전) 노트북 안 위젯 화면 — 웹 화면을 쓸 수 없을 때만\nfrom google.colab import output\noutput.enable_custom_widget_manager()\nui = study_ui.build_ui(ctrl, ASSIGN)\n"),
    code("# 기록 내려받기 (실험이 끝날 때마다)\nimport shutil\nfrom google.colab import files\n"
         "shutil.make_archive('study_logs', 'zip', 'study_logs')\nfiles.download('study_logs.zip')\n"),
]
nb = {"cells": cells, "metadata": {"accelerator": "GPU", "colab": {"gpuType": "T4"}, "kernelspec": {"name": "python3", "display_name": "Python 3"},
                                   "language_info": {"name": "python"}}, "nbformat": 4, "nbformat_minor": 0}
for c in nb["cells"]:
    c["source"] = c["source"].splitlines(keepends=True)
json.dump(nb, open(os.path.join(ROOT, "experiments/study_screen/study_screen.ipynb"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("cells", len(cells))

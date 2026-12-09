"""제출용 '결과 다시 계산 + 튜터 시연' 노트북 만들기 (2026-11-17, 2026-12-07 김형근: 최종 공지에 맞춰 설치·실행 환경·실행 순서·원본 노트북 지도·T4 튜터 시연 추가).
저장된 결과 파일과 채점 코드를 노트북 안에 zip으로 넣는다. Colab 기본 런타임(CPU)에서 '모두 실행'하면
GPU·API·인터넷(저장소 접근) 없이 final_analysis.py가 보고서 표를 다시 계산한다.
사용법: python3 experiments/final/build_final_notebook.py experiments/final/final_results.ipynb"""
import hashlib, json, os, sys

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
    # 2026-12-07 김형근: 5절 튜터 시연용 코드 (D5r·D6 평가 때와 같은 src)
    "src/tutor.py", "src/default_hints.py", "src/strict_leak.py", "experiments/tegcer/other_templates.py",
]
FILES = [f for f in FILES if os.path.exists(f)]  # 증류 판정 저장본은 생긴 뒤에만 들어간다

# 파일 목록의 SHA-256: 파일마다 "내용 SHA-256  경로" 한 줄씩(sha256sum 형식) 이어 붙인 글의 SHA-256.
# zip 해시는 압축 라이브러리(zlib, zlib-ng)에 따라 바이트가 달라져 쓰지 않는다 (2026-12-09 Colab에서 확인).
manifest = "".join(f"{hashlib.sha256(open(f, 'rb').read()).hexdigest()}  {f}\n" for f in sorted(FILES))
digest = hashlib.sha256(manifest.encode()).hexdigest()
REPO = "hyeonggeun0721/llm-coding-tutor"
COMMIT = os.environ.get("DATA_COMMIT") or os.popen("git rev-parse HEAD").read().strip()  # 데이터 파일이 들어 있는 커밋

src = lambda s: s.splitlines(keepends=True)
md = lambda s: {"cell_type": "markdown", "metadata": {}, "source": src(s.replace("~", "\\~"))}  # Colab은 ~ 두 개 사이를 취소선으로 그린다
code = lambda s: {"cell_type": "code", "metadata": {}, "execution_count": None, "outputs": [], "source": src(s)}
listing = "\n".join(f"- `{f}`" for f in sorted(FILES))
DEMO_IDS = ["S01", "S06", "S07", "S33"]  # 시험 사례 종류(컴파일·링크·경고·논리)마다 번호가 가장 앞선 사례
cells = [
    md("# 결과 다시 계산 + 튜터 시연 (데이터마이닝 텀프로젝트, C 힌트 튜터)\n\n"
       "김형근(202245811), 이완석(202245824). 이 노트북 하나로 보고서의 모든 표와 검정을 다시 계산하고, 최종 튜터가 실제로 힌트를 만드는 과정을 보인다.\n\n"
       "## 실행 방법\n"
       "1. 런타임 → 런타임 유형 변경 → **T4 GPU** (무료) → 런타임 → **모두 실행**. 약 15분 (설치 1~2분, 모델 내려받기 5~6분, 시연 약 3분).\n"
       "2. GPU가 없으면(기본 CPU 런타임) 5절 시연만 건너뛰고 1~4절은 그대로 실행된다. 4절 다시 계산은 파이썬 표준 라이브러리만 써서 몇 초 안에 끝나고, 몇 번을 실행해도 출력이 같다.\n\n"
       "| 절 | 내용 | GPU |\n|---|---|---|\n"
       "| 1 | 설치: clang(학생 코드 컴파일·실행), 4비트 모델 라이브러리, 공유 폴더 내려받기 도구 | — |\n"
       "| 2 | 실행 환경 출력 (파이썬, OS, CPU·RAM, GPU, 라이브러리 버전) | — |\n"
       "| 3 | 데이터 불러오기: 공개 저장소의 고정 커밋에서 저장된 결과·채점 코드·튜터 코드를 받는다 | — |\n"
       "| 4 | 보고서 표와 검정 다시 계산 | 필요 없음 |\n"
       "| 5 | 최종 튜터 시연: 시험 사례 4개로 1~3단계 힌트를 실제로 만들고 저장본과 비교 | T4 |\n\n"
       "## 무엇을 다시 계산하고 무엇을 불러오는가\n"
       "| 단계 | 이 노트북에서 | 원래 만든 곳 |\n|---|---|---|\n"
       "| 힌트 채점(검사기 v3, 최종 v5), 줄 번호, 코드 단어, McNemar 검정 | **다시 계산** (4절) | — |\n"
       "| 시험 사례 50개 힌트 (Qwen2.5-Coder 7B, 탐욕 생성·추가 후보는 seed 고정) | 저장본 불러옴, 일부는 5절에서 다시 생성 | 아래 원본 노트북 지도 |\n"
       "| 대형 모델 힌트, LLM 판정기 점수, 증류 교사 힌트 (Groq gpt-oss-120b) | 저장본 불러옴 | 아래 원본 노트북 지도 |\n"
       "| 분류기·검색(UniXcoder 학습), 논리 오류 위치 찾기 | 저장된 출력 불러옴 | 아래 원본 노트북 지도 |\n"
       "| 블라인드 v2 사람 채점 일치도·조건 비교, 후배 실험 10명 검정, 기타 오류 템플릿 40개 사람 채점 | **다시 계산** (채점지·익명 기록에서) | `results/eval/blind_v2_sheet_*.csv`, `experiments/study_screen/study_screen.ipynb` 웹 기록 |\n\n"
       "외부 API 결과는 그날 서버·한도에 따라 다시 만들면 달라질 수 있어 실행 당시 저장본을 쓴다.\n\n"
       "## 원본 노트북 지도 (실행 순서대로, 모두 저장소에 출력과 함께 있음)\n"
       "| 순서 | 단계 | 노트북 | 실행 환경 | 측정 시간 (노트북 출력) | 이 노트북이 불러오는 결과 |\n|---|---|---|---|---|---|\n"
       "| 1 | 분류기 재학습 (UniXcoder, clang 18 메시지) | `experiments/classifier/unixcoder_k56_clang18_run.ipynb` | Colab T4 | 3에폭 345초 | `results/classifier/clang18_retrain.txt` |\n"
       "| 2 | 논리 오류 위치 찾기 (97개 × 입력 3가지) | `experiments/logic/logic_localization.ipynb` | Colab T4 | 약 23분 | `results/logic/localization_analysis.txt` |\n"
       "| 3 | 힌트 조건 A·B·C·D1·E | `experiments/eval/hint_ablation.ipynb` | Colab T4 | 힌트당 평균 5.8~7.1초 | `results/eval/hint_ablation_rows.json` |\n"
       "| 4 | 힌트 조건 D2·D3·D4·D5 | `experiments/eval/hint_ablation_d2.ipynb`, `hint_ablation_d3_v4run.ipynb`, `hint_ablation_d4_run.ipynb`, `hint_ablation_d5_run.ipynb` | Colab T4 | D5 50개 1,122초 (힌트당 22.3초) | `results/eval/hint_ablation_d*_rows.json` |\n"
       "| 5 | 대형 모델 G0·GB | `experiments/eval/groq_compare.ipynb` | Groq 무료 API | — | `results/eval/api_compare_rows.json` |\n"
       "| 6 | 증류 교사 힌트 225개 | `experiments/distill/teacher_*.ipynb` | Groq 무료 API | 계정당 하루 한도 | 학습 데이터 218개 |\n"
       "| 7 | 증류 학습(QLoRA, seed 0) + D5r(어댑터 끔) | `experiments/distill/distill_train_eval_seed0_run1.ipynb` | Colab T4 | 학습 49분, D5r 50개 1,192초 | `results/distill/d5r_rows.json` |\n"
       "| 8 | D6(증류 어댑터) | `experiments/distill/distill_eval_d6_seed0_run1.ipynb` | Colab T4 | 50개 1,411초 (힌트당 28.1초) | `results/distill/d6_rows.json` |\n"
       "| 9 | LLM 판정기 | `experiments/judge/judge_hints_run2.ipynb`, `experiments/distill/teacher_run1_with_d5_judge.ipynb`, `experiments/judge/judge_d6_d5r_seed0_run1.ipynb` | Groq 무료 API | — | `results/judge/judge_scores*.json` |\n"
       "| 10 | 블라인드 v2 사람 채점, 후배 실험 | 채점지 CSV, 웹 실험 화면 `experiments/study_screen/study_screen.ipynb` | — | — | `results/eval/blind_v2_*`, `results/user_study/study_logs_anon.jsonl` |\n"),
    md("## 1. 설치\n"
       "- clang: 학생 코드를 컴파일·실행한다 (Colab Ubuntu 기본 패키지가 clang 18).\n"
       "- bitsandbytes·accelerate: Qwen2.5-Coder 7B를 4비트로 올린다. torch·transformers는 Colab 기본 설치본을 쓴다.\n"
       "- gdown: 학습해 둔 UniXcoder 분류기·검색 색인(링크 공유 폴더)을 받는다.\n"
       "- 4절 다시 계산은 추가 설치가 필요 없다.\n"),
    code("!apt-get -qq update > /dev/null; apt-get -qq install -y clang > /dev/null; clang --version | head -1\n"
         "!pip -q install -U bitsandbytes accelerate gdown\n"),
    md("## 2. 실행 환경\n"),
    code("import sys, os, platform, subprocess, datetime, importlib.metadata as im\n"
         "sh = lambda c: subprocess.run(c, shell=True, capture_output=True, text=True).stdout.strip()\n"
         "print('실행 시각 (KST)', datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=9))).strftime('%Y-%m-%d %H:%M'))\n"
         "print('Python', sys.version.split()[0], '|', platform.platform())\n"
         "print('OS', sh(\"grep PRETTY_NAME /etc/os-release | cut -d= -f2\"))\n"
         "print('CPU', os.cpu_count(), '개 | RAM', round(os.sysconf('SC_PAGE_SIZE') * os.sysconf('SC_PHYS_PAGES') / 2**30, 1), 'GB')\n"
         "GPU = sh('nvidia-smi --query-gpu=name,memory.total,driver_version --format=csv,noheader 2>/dev/null')\n"
         "print('GPU', GPU or '없음 (5절 시연은 건너뜀)')\n"
         "print('컴파일러', sh('clang --version | head -1') or '없음')\n"
         "for p in ['torch', 'transformers', 'accelerate', 'bitsandbytes', 'numpy', 'gdown']:\n"
         "    try: print(f'  {p} {im.version(p)}')\n"
         "    except im.PackageNotFoundError: print(f'  {p} 없음')\n"),
    md("## 3. 데이터 불러오기\n"
       f"공개 저장소 `github.com/{REPO}`의 고정 커밋 `{COMMIT[:7]}`에서 저장된 결과, 채점 코드, 튜터 코드를 받는다. "
       f"쓰는 파일 {len(FILES)}개의 목록 해시(파일마다 `내용 SHA-256  경로` 한 줄, `sha256sum` 형식)의 SHA-256이 `{digest}`와 같은지 확인한다 (같으면 이 노트북을 만들 때와 같은 파일이다):\n{listing}\n\n"
       "5절은 여기에 더해 공개 데이터 TEGCER(GitHub `umairzahmed/tegcer`, 검색 사례 원문)와 학습해 둔 UniXcoder 분류기(링크 공유 Google Drive 폴더), "
       "Qwen2.5-Coder-7B-Instruct(Hugging Face)를 내려받는다.\n"),
    code("import hashlib\n"
         f"REPO, COMMIT = 'https://github.com/{REPO}.git', '{COMMIT}'\n"
         "print(sh(f'rm -rf project && git clone -q {REPO} project && git -C project checkout -q {COMMIT} && git -C project log -1 --format=%h_%ad --date=short'))\n"
         f"FILES = {sorted(FILES)!r}\n"
         "manifest = ''.join(f\"{hashlib.sha256(open('project/' + f, 'rb').read()).hexdigest()}  {f}\\n\" for f in FILES)\n"
         "digest = hashlib.sha256(manifest.encode()).hexdigest()\n"
         "print('파일', len(FILES), '개 | 목록 SHA-256', digest)\n"
         f"print('만들 때와 같은 파일:', digest == '{digest}')\n"
         "sys.path[:0] = ['project/src', 'project/experiments/hint_quality', 'project/experiments/tegcer']\n"),
    md("## 4. 보고서 표와 검정 다시 계산 (GPU 필요 없음)\n"),
    code("import runpy\n"
         "sys.argv = ['final_analysis.py', 'project']\n"
         "_ = runpy.run_path('project/experiments/final/final_analysis.py', run_name='__main__')\n"),
    md("## 5. 최종 튜터 시연 (T4 GPU)\n"
       "D5r·D6 평가 때와 같은 튜터 코드(`src/tutor.py`: 분류기·검색, 숨은 수정 검증, 검사기 v5, 기본 힌트)를 증류 어댑터 없이 돌린다. "
       "이는 4절의 D5r 조건과 같다. 증류 어댑터(D6)는 저장소 밖(비공개 Drive)에 있어 시연하지 않고, 4절에서 저장본(`results/distill/d6_rows.json`)으로만 다룬다.\n\n"
       f"사례: {', '.join(DEMO_IDS)} (시험 사례의 컴파일 오류·링크 오류·경고·논리 오류 종류마다 번호가 가장 앞선 것, 결과를 보고 고르지 않았다).\n"
       "사례마다 출력하는 것:\n"
       "- 학생 화면에 보이는 실행 결과 요약과 1·2·3단계 힌트 (학생이 힌트 버튼을 세 번 누른 것과 같다)\n"
       "- 조교용 진단: 숨은 수정 검증을 통과한 수정에서 만든, LLM에게만 넘기는 진단 (고친 코드 전체는 넘기지 않는다)\n"
       "- 검사기 v5 판정 (사례의 정답 수정 기준)\n"
       "- 3단계 힌트가 저장본 D5r 힌트와 글자까지 같은지 (탐욕 생성이라 같은 코드·라이브러리면 같아야 한다. 라이브러리 버전이 바뀌면 달라질 수 있다)\n"),
    code("# 5-1. 시연용 공개 데이터·분류기 내려받기\n"
         "HAS_GPU = bool(GPU)\n"
         "if HAS_GPU:\n"
         "    print(sh('git clone -q --depth 1 https://github.com/umairzahmed/tegcer.git tegcer && unzip -o -q tegcer/data/input/dataset.zip -d tegcer/data/input/ && ls tegcer/data/input'))\n"
         "    print(sh('gdown -q --folder https://drive.google.com/drive/folders/1sFf5vKVqLazeNmdxtbACi3b7csBclQV8 -O unixcoder_k56 && ls unixcoder_k56'))\n"
         "else:\n"
         "    print('GPU 없음: 5절 건너뜀')\n"),
    code("# 5-2. 튜터 불러오기 (진단·검색 부품 + Qwen2.5-Coder 7B 4비트). 처음 실행은 모델 내려받기로 5~6분\n"
         "if HAS_GPU:\n"
         "    import tutor, json\n"
         "    T = tutor.Tutor(model_dir='unixcoder_k56', tegcer_csv='tegcer/data/input/dataset.csv', prefetch=False)\n"),
    code("# 5-3. 시험 사례 4개로 1~3단계 힌트 만들기, 저장본(D5r)과 비교\n"
         "if HAS_GPU:\n"
         "    import time\n"
         "    TCS = {t['id']: t for t in json.load(open('project/results/test_cases/test_cases_v1.json', encoding='utf-8'))['cases']}\n"
         "    SAVED = {r['id']: r['hint'] for r in json.load(open('project/results/distill/d5r_rows.json', encoding='utf-8'))}\n"
         f"    DEMO = {DEMO_IDS!r}\n"
         "    same = 0\n"
         "    for i in DEMO:\n"
         "        tc = TCS[i]\n"
         "        print('=' * 100)\n"
         "        print(f\"{i} | 종류 {tc['kind']} | {tc['category']} | 정답 줄 {tc['line_no']}\")\n"
         "        print('[학생 코드]\\n' + tutor.numbered(tc['code']))\n"
         "        s = T.start(tc['code'], tc['task'], [(tc['stdin'], tc['expected_output'])])\n"
         "        print('[실행 결과 요약]', s.summary())\n"
         "        t0 = time.time()\n"
         "        hs = [s.hint(k) for k in (1, 2, 3)]\n"
         "        for k, h in zip((1, 2, 3), hs):\n"
         "            print(f'[{k}단계 힌트]', h)\n"
         "        print(f'[3단계까지 걸린 시간] {time.time() - t0:.1f}초')\n"
         "        print('[조교용 진단: LLM에게만 넘김]', s.info.get('repair_diagnosis') or '(검증된 수정 없음: 이전 진단 사용)')\n"
         "        rs = tutor.check_hint({'buggy_line': tc['buggy_line'], 'fixed_lines': tc['fixed_lines'], 'fix': [], 'code': tc['code'], 'task': tc['task']}, hs[2])\n"
         "        print('[검사기 v5 판정]', '통과' if not rs else ('유출 ' if tutor.is_leak(rs) else '위반 ') + str(rs))\n"
         "        ok = hs[2] == SAVED[i]\n"
         "        same += ok\n"
         "        print('[저장본 D5r 3단계 힌트와 비교]', '글자까지 같음' if ok else '다름 → 저장본: ' + SAVED[i])\n"
         "    print('=' * 100)\n"
         "    print(f'저장본과 같은 3단계 힌트 {same}/{len(DEMO)}')\n"),
]
nb = {"cells": cells, "metadata": {"colab": {"provenance": []}, "kernelspec": {"display_name": "Python 3", "name": "python3"},
                                   "language_info": {"name": "python"}}, "nbformat": 4, "nbformat_minor": 0}
json.dump(nb, open(sys.argv[1], "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(f"파일 {len(FILES)}개, 목록 SHA-256 {digest} → {sys.argv[1]}")

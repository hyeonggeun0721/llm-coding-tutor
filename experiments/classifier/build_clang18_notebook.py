"""개선 3번: 분류기를 clang 18 메시지로 다시 학습하는 노트북(unixcoder_k56_clang18.ipynb)을 만든다.
기존 노트북(experiments/tegcer/unixcoder_k56_retrieval.ipynb)을 바탕으로:
  - Colab에서 TEGCER 전체를 clang 18로 다시 컴파일한다(recompile_clang18.py, 약 4분).
  - 분할은 그대로(원래 clang 오류가 있는 행, random_state=0) 두고 입력 텍스트만 clang 18 메시지로 바꾼다. 그래서 예전 모델과 같은 시험 분할로 비교된다.
  - 학습 전에 지금 쓰는 모델(unixcoder_k56, 링크 공유 폴더)을 clang 18 입력으로 채점한다 = 실제 사용 상황의 현재 성능.
  - 새 모델·검색 색인은 unixcoder_k56_clang18 폴더에 저장한다(드라이브 연결 시 드라이브, 아니면 런타임 디스크).
사용법: python3 experiments/classifier/build_clang18_notebook.py experiments/classifier/unixcoder_k56_clang18.ipynb"""
import sys, json, copy

base = json.load(open("experiments/tegcer/unixcoder_k56_retrieval.ipynb", encoding="utf-8"))
cells = copy.deepcopy(base["cells"])
for c in cells:
    if c["cell_type"] == "code":
        c["outputs"], c["execution_count"] = [], None
src = lambda s: s.splitlines(keepends=True)
recompile = open("experiments/classifier/recompile_clang18.py", encoding="utf-8").read()

cells[0]["source"] = src(
    "# 개선 3번: 분류기를 clang 18 메시지로 다시 학습 (데이터마이닝 텀프로젝트)\n\n"
    "분류기는 TEGCER에 들어 있는 예전 clang 메시지로 학습했지만, 튜터는 실행 때 clang 18 메시지를 받는다. "
    "TEGCER 전체를 clang 18로 다시 컴파일해 보니 첫 메시지 틀이 같은 행은 88.4%, 메시지 3개가 모두 같은 행은 83.9%였다 "
    "(`results/classifier/clang18_stats.txt`).\n\n"
    "1. 지금 모델을 clang 18 입력으로 채점(실제 사용 상황의 현재 성능)\n"
    "2. 같은 분할·같은 설정으로 clang 18 입력에 다시 학습\n"
    "3. 분류(확신 0.8에서 맞는 구체적 진단 / 틀린 구체적 진단)와 유사 사례 검색을 비교하고 새 모델을 `unixcoder_k56_clang18`에 저장\n\n"
    "런타임: T4 GPU / 실행: 런타임 > 모두 실행. 드라이브 연결 창이 뜨면 허용해야 드라이브에 저장된다(안 하면 런타임 디스크에 저장).")
cells[1]["source"] = src(
    "# TEGCER 공개 저장소(Ahmed 외, ASE 2019, GPL-3.0) + clang 18 + 지금 쓰는 모델(링크 공유 폴더)\n"
    "!apt-get -qq update > /dev/null; apt-get -qq install -y clang > /dev/null && clang --version | head -1\n"
    "!pip -q install -U gdown\n"
    "!git clone -q --depth 1 https://github.com/umairzahmed/tegcer.git tegcer\n"
    "!unzip -o -q tegcer/data/input/dataset.zip -d tegcer/data/input/\n"
    "!gdown -q --folder https://drive.google.com/drive/folders/1g7RHLNSF2OOnlfrVnmUsaZxquIsumVzM -O unixcoder_k56\n"
    "import torch; print('GPU:', torch.cuda.get_device_name(0) if torch.cuda.is_available() else '없음')\n")
cells.insert(2, {"cell_type": "code", "metadata": {}, "execution_count": None, "outputs": [],
                 "source": src("%%writefile recompile_clang18.py\n" + recompile)})
cells.insert(3, {"cell_type": "code", "metadata": {}, "execution_count": None, "outputs": [],
                 "source": src("# TEGCER 21,995행을 clang 18로 다시 컴파일 (CPU 2개 기준 약 4분)\n"
                               "!sed -i 's/\"clang-18\"/\"clang\"/' recompile_clang18.py\n"
                               "!python3 recompile_clang18.py tegcer/data/input/dataset.csv tegcer_clang18.jsonl 4 | tail -1\n")})
# 데이터 준비 셀: 분할은 원래 errorClang 기준 그대로, 텍스트만 clang 18
prep_i = next(i for i, c in enumerate(cells) if "===== 데이터 준비" in "".join(c["source"]))
prep = "".join(cells[prep_i]["source"])
prep = prep.replace('''def clang_view(r):
    """실제 사용 상황: 컴파일러가 가리킨 줄과 바로 윗줄, 그리고 오류 메시지(최대 3개)만 본다."""
    m = LINE_RE.search(r["errorClang"])''', '''import json
NEW = {}
for l in open("tegcer_clang18.jsonl", encoding="utf-8"):
    d = json.loads(l)
    NEW[d["i"]] = d["stderr"]
N_FALLBACK = 0


def clang_view(r, err=None):
    """실제 사용 상황: 컴파일러가 가리킨 줄과 바로 윗줄, 그리고 오류 메시지(최대 3개)만 본다. err로 메시지 출처를 바꾼다."""
    err = r["errorClang"] if err is None else err
    m = LINE_RE.search(err)''')
prep = prep.replace('''    msgs = " ; ".join(x[1] for x in LINE_RE.findall(r["errorClang"])[:3])''', '''    msgs = " ; ".join(x[1] for x in LINE_RE.findall(err)[:3])''')
prep = prep.replace('''texts, labels = [], []
for r in rows:
    v = clang_view(r)
    if v is None:
        continue
    texts.append(v)
    labels.append(r["errSet_diffs"])''', '''texts, texts_old, labels = [], [], []
for i, r in enumerate(rows):
    v = clang_view(r)            # 분할을 예전과 같게: 원래 메시지에 오류가 있는 행만
    if v is None:
        continue
    v18 = clang_view(r, NEW.get(i, ""))
    if v18 is None:              # clang 18에서는 오류가 안 나는 드문 행(약 0.1%)은 예전 입력을 그대로 쓴다
        v18, N_FALLBACK = v, N_FALLBACK + 1
    texts.append(v18)
    texts_old.append(v)
    labels.append(r["errSet_diffs"])
print("clang 18 입력이 예전과 다른 행:", sum(a != b for a, b in zip(texts, texts_old)), "/", len(texts), "| 예전 입력으로 대신한 행:", N_FALLBACK)''')
cells[prep_i]["source"] = src(prep)
# 학습 전에 지금 모델 채점
old_eval = '''# ===== 셀 0: 지금 쓰는 모델(unixcoder_k56)을 예전 입력 / clang 18 입력으로 채점 (같은 시험 분할) =====
import json as _json
from transformers import AutoModelForSequenceClassification as _AM, AutoTokenizer as _AT
_meta = _json.load(open("unixcoder_k56/labels.json", encoding="utf-8"))
_tok = _AT.from_pretrained("unixcoder_k56")
_clf = _AM.from_pretrained("unixcoder_k56").to("cuda" if torch.cuda.is_available() else "cpu").eval()
_LID = {n: i for i, n in enumerate(_meta["names"])}
_yt = np.array([_LID.get(labels[i], _LID[_meta["other"]]) for i in te])
OLD = {}
for name, src_texts in (("예전 입력", texts_old), ("clang 18 입력", texts)):
    probs = []
    with torch.no_grad():
        for s in range(0, len(te), 128):
            enc = _tok([src_texts[i] for i in te[s:s + 128]], truncation=True, max_length=_meta["max_len"], padding="max_length", return_tensors="pt").to(_clf.device)
            with torch.autocast(device_type="cuda", dtype=torch.float16, enabled=torch.cuda.is_available()):
                probs.append(torch.softmax(_clf(**enc).logits.float(), -1).cpu())
    p = torch.cat(probs).numpy()
    pr, cf = p.argmax(1), p.max(1) >= _meta["threshold"]
    oth = _LID[_meta["other"]]
    OLD[name] = (float(((pr == _yt) & (_yt != oth) & cf).mean()), float(((pr != _yt) & (pr != oth) & cf).mean()))
    print(f"OLD_MODEL {name} | 맞는 구체적 진단 {OLD[name][0]:.1%} | 틀린 구체적 진단 {OLD[name][1]:.1%}")
del _clf
torch.cuda.empty_cache()
'''
cells.insert(prep_i + 1, {"cell_type": "code", "metadata": {}, "execution_count": None, "outputs": [], "source": src(old_eval)})
# 저장 위치 이름 바꾸기
for c in cells:
    s = "".join(c["source"])
    if "SAVE_DIR" in s:
        s = s.replace("models/unixcoder_k56\"", "models/unixcoder_k56_clang18\"").replace('"/content/unixcoder_k56"', '"/content/unixcoder_k56_clang18"')
        s = s.replace('"input": "컴파일러가 가리킨 줄의 윗줄 + 그 줄 + 오류 메시지(최대 3개)"', '"input": "컴파일러가 가리킨 줄의 윗줄 + 그 줄 + clang 18 오류 메시지(최대 3개)"')
        s = s.replace("(지난 실험: 39.9% / 4.6%)", "(예전 모델 clang 18 입력: {OLD['clang 18 입력'][0]:.1%} / {OLD['clang 18 입력'][1]:.1%})")
        c["source"] = src(s)
nb = dict(base, cells=cells)
json.dump(nb, open(sys.argv[1], "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("셀", len(cells), "→", sys.argv[1])

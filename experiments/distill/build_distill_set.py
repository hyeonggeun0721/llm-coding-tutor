"""개선 4번(증류) 학습 입력 만들기: build_pool.py(개선 2번 후보 모음)와 같은 방식으로 더 많이 뽑는다.
- 컴파일 오류: TEGCER 학습 분할의 오류-수정 유형 상위 150개 x 최대 2개, 논리 오류: C-Pack-IPAs 과제마다 최대 12개.
- 개선 2번 후보 모음(pool_raw.json)에 이미 있는 것은 뺀다(그 89개 힌트는 따로 학습 데이터에 더한다).
- 평가 오염 방지: 시험 사례 50개·후배 실험 문제 4개와 코드가 70% 이상 같은 것은 뺀다.
아래는 원래 build_pool.py 설명.
개선 2번: 사례별로 고르는 퓨샷 예시의 후보 모음(풀) 만들기 — 힌트를 붙이기 전 단계.
- 컴파일 오류: TEGCER 학습 분할(분류기 실험과 같은 80/20, random_state=0)에서 오류-수정 유형 상위 40개 x 1~2개.
  지금의 clang으로 다시 컴파일해 메시지를 만들고, 원래 코드와 고친 코드의 차이로 진단을 만든다(실행 시 숨은 수정 진단과 같은 형식).
- 논리 오류: C-Pack-IPAs 사람 라벨 오답 중 고친 코드(_fixed.c)가 있고 값이 틀린 것.
- 시험 사례 50개·실험 문제와는 출처가 달라 겹치지 않는다. 힌트는 make_hints 노트북에서 붙인다.
사용법: python3 build_pool.py <dataset.csv> <C-Pack-IPAs 경로> <출력 json>"""
import sys, os, csv, re, json, random, subprocess, tempfile, collections
import numpy as np
from sklearn.model_selection import train_test_split
sys.path[:0] = [os.path.join(os.path.dirname(__file__), "..", "..", "src"), os.path.join(os.path.dirname(__file__), "..", "tegcer"),
                os.path.join(os.path.dirname(__file__), "..", "hint_quality")]
import tutor

random.seed(0)
csv.field_size_limit(10 ** 9)
LINE_RE = re.compile(r"^[^\n:]*:(\d+):\d+: error: (.*)$", re.M)
rows = [r for r in csv.DictReader(open(sys.argv[1], newline="", encoding="utf-8", errors="replace")) if LINE_RE.search(r["errorClang"])]
labels = [r["errSet_diffs"] for r in rows]
tr, te = train_test_split(np.arange(len(rows)), test_size=0.2, random_state=0)
by_label = collections.defaultdict(list)
for i in tr:
    by_label[labels[i]].append(i)
top = sorted(by_label, key=lambda k: -len(by_label[k]))[:150]
pool = []
d = tempfile.mkdtemp()


def clang_msg(code):
    p = os.path.join(d, "p.c"); open(p, "w").write(code)
    r = subprocess.run(["clang", "-fsyntax-only", "-w", p], capture_output=True, text=True)
    m = LINE_RE.search(r.stderr)
    return (int(m.group(1)), m.group(2)) if m else None


def diagnosis(code, fixed):
    hunks = tutor.diff_hunks(code, fixed)
    if not hunks or sum(max(len(o), len(n)) for _, o, n in hunks) > 3:
        return None
    line, old, new = hunks[0]
    add, rem = tutor.token_change(old, new)
    where = f"{line}번째 줄" if old else f"{line}번째 줄 다음"
    parts = [f"{where}({' / '.join(x.strip() for x in old) or '빠진 문장'})을 고쳐야 한다."]
    if add:
        parts.append("고치면서 새로 들어가는 것: " + ", ".join(dict.fromkeys(add)))
    if rem:
        parts.append("고치면서 빠지는 것: " + ", ".join(dict.fromkeys(rem)))
    parts.append("이 수정으로 컴파일과 모든 테스트가 통과함을 확인했다.")
    return {"diagnosis": " ".join(parts), "line": line, "buggy_line": " ".join(old), "fixed_lines": new or [""]}


for lab in top:
    got = 0
    for i in random.sample(by_label[lab], min(15, len(by_label[lab]))):
        r = rows[i]
        code, fixed = r["sourceText"].rstrip(), r["targetText"].rstrip()
        if code.count("\n") > 40:
            continue
        m = clang_msg(code)
        dg = diagnosis(code, fixed)
        if not m or not dg or clang_msg(fixed):
            continue
        pool.append({"id": f"T{i}", "kind": "compile", "label": lab, "task": "", "code": code,
                     "result": f"컴파일 오류 ({m[0]}번째 줄): {m[1]}", "message": m[1], **dg})
        got += 1
        if got == 2:
            break
n_compile = len(pool)

root = sys.argv[2]
S = os.path.join(root, "semantically_incorrect_submissions")
cands = []
for dp, dn, fn in sorted(os.walk(S)):
    fx = [f for f in fn if f.endswith("_fixed.c")]
    if "info.md" not in fn or not fx or not os.path.isdir(os.path.join(dp, "outputs")):
        continue
    p = os.path.relpath(dp, S).split(os.sep)
    lab, ex = p[1], p[2]
    code = open(os.path.join(dp, os.path.basename(dp) + ".c"), errors="replace").read().rstrip()
    fixed = open(os.path.join(dp, fx[0]), errors="replace").read().rstrip()
    if code.count("\n") > 40:
        continue
    fail = None
    for f in sorted(x for x in os.listdir(os.path.join(dp, "outputs")) if x.endswith(".out")):
        e = os.path.join(root, "tests", lab, ex, f)
        if not os.path.exists(e):
            continue
        got, exp = open(os.path.join(dp, "outputs", f), errors="replace").read(), open(e, errors="replace").read()
        if re.sub(r"\s+", "", got) != re.sub(r"\s+", "", exp) and not tutor.is_extra(got, exp):
            fail = (open(os.path.join(root, "tests", lab, ex, f[:-4] + ".in"), errors="replace").read(), exp, got)
            break
    dg = diagnosis(code, fixed)
    if not fail or not dg:
        continue
    t = open(os.path.join(root, "IPAs_description", lab.capitalize() + ".md"), errors="replace").read()
    m = re.search(r"^## " + ex.capitalize() + r"\b.*?$(.*?)(?=^## |\Z)", t, re.M | re.S)
    head = re.search(r"^## " + ex.capitalize() + r"\b.*$", t, re.M)
    task = ((head.group(0)[3:] + "\n") if head else "") + (m.group(1).strip()[:600] if m else "")
    cands.append({"id": "C" + os.path.basename(dp), "kind": "logic", "label": f"{lab}/{ex}", "task": task, "code": code,
                  "result": f"컴파일은 성공. 입력: {fail[0].strip()[:80]} / 실행 결과: {fail[2].strip()[:80]} (기대 출력: {fail[1].strip()[:80]})",
                  "message": "", **dg})
# 과제마다 고르게 최대 5개
per = collections.defaultdict(list)
for c in cands:
    per[c["label"]].append(c)
for lab in per:
    pool += random.sample(per[lab], min(12, len(per[lab])))
# 개선 2번 후보와 겹치는 것, 시험 사례·실험 문제와 비슷한 것 빼기
import difflib
here = os.path.join(os.path.dirname(__file__), "..", "..")
seen = {x["id"] for x in json.load(open(os.path.join(here, "experiments/fewshot/pool_raw.json"), encoding="utf-8"))}
sys.path.insert(0, os.path.join(here, "experiments/user_study"))
from problems import PROBLEMS
norm = lambda c: re.sub(r"\s+", "", c)
ref = [norm(t["code"]) for t in json.load(open(os.path.join(here, "results/test_cases/test_cases_v1.json"), encoding="utf-8"))["cases"]] + [norm(p["code"]) for p in PROBLEMS.values()]
before = len(pool)
pool = [x for x in pool if x["id"] not in seen and max(difflib.SequenceMatcher(None, norm(x["code"]), r, autojunk=False).ratio() for r in ref) < 0.7]
print(f"겹침·유사로 뺀 것 {before - len(pool)}개")
n_compile = sum(x["kind"] == "compile" for x in pool)
json.dump(pool, open(sys.argv[3], "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(f"풀 {len(pool)}개: 컴파일 오류 {n_compile} (유형 {len({p['label'] for p in pool if p['kind'] == 'compile'})}개), 논리 오류 {len(pool) - n_compile} (과제 {len(per)}개)")
print("예:", pool[0]["result"], "|", pool[0]["diagnosis"])
print("예:", pool[-1]["result"][:120], "|", pool[-1]["diagnosis"])

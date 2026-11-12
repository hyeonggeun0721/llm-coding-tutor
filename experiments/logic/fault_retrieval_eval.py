"""결함 라벨 검색 평가 (C-Pack-IPAs의 사람 라벨 334개).
라벨 있는 오답을 하나씩 빼 놓고, 같은 과제의 다른 라벨 오답 중 가장 비슷한 것을 찾아 결함 유형이 겹치는지 본다.
출력 결과만 말하는 유형(Incorrect Output, Presentation Error)은 빼고, 실제 원인 유형만 비교한다.
사용법: python3 fault_retrieval_eval.py <C-Pack-IPAs 경로> [임베딩 .npy 경로들...]"""
import os, re, sys, json, collections
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer

root = sys.argv[1]
S = os.path.join(root, "semantically_incorrect_submissions")
OUTCOME = {"Incorrect Output", "Presentation Error"}
items = []
for dp, dn, fn in sorted(os.walk(S)):
    if "info.md" not in fn:
        continue
    t = open(os.path.join(dp, "info.md"), errors="replace").read()
    m = re.search(r"fault_types:\s*\[(.*?)\]", t)
    if not m:
        continue
    types = {s.strip() for s in m.group(1).split(",") if s.strip()}
    p = os.path.relpath(dp, S).split(os.sep)
    code = open(os.path.join(dp, os.path.basename(dp) + ".c"), errors="replace").read()
    stu = re.search(r"stu_(\d+)", p[-1]).group(1)
    items.append({"ex": p[1] + "/" + p[2], "stu": p[0] + "/" + stu, "types": types, "cause": types - OUTCOME, "code": code, "path": os.path.relpath(dp, root)})
print(f"라벨 오답 {len(items)}개 | 원인 유형이 있는 것 {sum(bool(x['cause']) for x in items)}개")


def evaluate(name, sim):
    """sim: N x N 유사도. 같은 과제, 자기 자신 제외, 원인 유형 있는 후보만."""
    h1 = h3 = n = 0
    for i, it in enumerate(items):
        if not it["cause"]:
            continue
        # 같은 학생의 다른 제출은 후보에서 뺀다 (같은 버그가 반복돼 점수가 부풀 수 있음)
        cand = [j for j, jt in enumerate(items) if j != i and jt["ex"] == it["ex"] and jt["cause"] and jt["stu"] != it["stu"]]
        if not cand:
            continue
        n += 1
        order = sorted(cand, key=lambda j: -sim[i, j])
        h1 += bool(items[order[0]]["cause"] & it["cause"])
        h3 += any(items[j]["cause"] & it["cause"] for j in order[:3])
    print(f"RET {name:<22} | 평가 {n}개 | top1 원인 유형 일치 {h1 / n:.1%} | top3 {h3 / n:.1%}")
    return h1 / n, h3 / n


# 기준선 1: 과제 안에서 가장 흔한 원인 유형을 찍는다 (유사도 없이)
h1 = n = 0
for i, it in enumerate(items):
    if not it["cause"]:
        continue
    others = collections.Counter(t for j, jt in enumerate(items) if j != i and jt["ex"] == it["ex"] and jt["stu"] != it["stu"] for t in jt["cause"])
    if not others:
        continue
    n += 1
    h1 += others.most_common(1)[0][0] in it["cause"]
print(f"RET {'과제별 최빈 유형(기준선)':<22} | 평가 {n}개 | top1 원인 유형 일치 {h1 / n:.1%}")

# 기준선 2: 무작위 후보 (기댓값)
rng = np.random.default_rng(0)
evaluate("무작위", rng.random((len(items), len(items))))

TOKP = r'"(?:\\.|[^"\\])*"|[A-Za-z_]\w*|\d+\.\d+|\d+|==|<=|>=|!=|&&|\|\||\+\+|--|[^\s\w]'
X = TfidfVectorizer(token_pattern=TOKP, lowercase=False, ngram_range=(1, 3), sublinear_tf=True).fit_transform([x["code"] for x in items])
evaluate("TF-IDF", (X @ X.T).toarray())

for path in sys.argv[2:]:
    E = np.load(path).astype(np.float32)
    E /= np.linalg.norm(E, axis=1, keepdims=True)
    evaluate(os.path.basename(path).replace(".npy", ""), E @ E.T)

with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "fault_items_order.json"), "w") as f:
    json.dump([x["path"] for x in items], f)

# 테스트 결과 패턴: 어느 테스트에서 어떻게 틀렸는지(통과/공백만 다름/추가 문구/값 틀림)를 비교한다
norm_ws = lambda s: re.sub(r"\s+", "", s)
def test_vector(it):
    sub = os.path.join(root, it["path"]); lab, ex = it["ex"].split("/")
    outs = sorted(f for f in os.listdir(os.path.join(sub, "outputs")) if f.endswith(".out")) if os.path.isdir(os.path.join(sub, "outputs")) else []
    v = {}
    for f in outs:
        exp_p = os.path.join(root, "tests", lab, ex, f)
        if not os.path.exists(exp_p):
            continue
        got, exp = open(os.path.join(sub, "outputs", f), errors="replace").read(), open(exp_p, errors="replace").read()
        v[f] = "pass" if got == exp else "ws" if norm_ws(got) == norm_ws(exp) else "extra" if norm_ws(exp) in norm_ws(got) else "wrong"
    return v
vecs = [test_vector(it) for it in items]
sim_t = np.zeros((len(items), len(items)))
for i in range(len(items)):
    for j in range(len(items)):
        keys = set(vecs[i]) | set(vecs[j])
        sim_t[i, j] = sum(vecs[i].get(k) == vecs[j].get(k) for k in keys) / max(len(keys), 1)
evaluate("테스트 결과 패턴", sim_t + 1e-3 * rng.random(sim_t.shape))
Xd = (X @ X.T).toarray()
evaluate("테스트 패턴 + TF-IDF", sim_t + 0.5 * Xd)

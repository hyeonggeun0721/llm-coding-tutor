"""LLM 결함 위치 찾기 평가용 사례 만들기: C-Pack-IPAs 라벨 오답 중 값이 틀린(출력 형식 문제가 아닌) 것.
각 사례: 코드, 결함 줄 번호(사람 라벨), 결함 유형, 과제 설명, 처음 실패한 테스트의 입력·기대 출력·실제 출력.
사용법: python3 build_localization_cases.py <C-Pack-IPAs 경로> <출력 json>"""
import os, re, sys, json

root, out = sys.argv[1], sys.argv[2]
S = os.path.join(root, "semantically_incorrect_submissions")
norm_ws = lambda s: re.sub(r"\s+", "", s)


def description(lab, ex):
    t = open(os.path.join(root, "IPAs_description", lab.capitalize() + ".md"), errors="replace").read()
    m = re.search(r"^## " + ex.capitalize() + r"\b.*?$(.*?)(?=^## |\Z)", t, re.M | re.S)
    head = re.search(r"^## " + ex.capitalize() + r"\b.*$", t, re.M)
    return ((head.group(0)[3:] + "\n") if head else "") + (m.group(1).strip() if m else "")


cases = []
for dp, dn, fn in sorted(os.walk(S)):
    if "info.md" not in fn:
        continue
    info = open(os.path.join(dp, "info.md"), errors="replace").read()
    fl = re.search(r"faulty_lines:\s*\[(.*?)\]", info)
    ft = re.search(r"fault_types:\s*\[(.*?)\]", info)
    if not fl or not ft:
        continue
    p = os.path.relpath(dp, S).split(os.sep)
    year, lab, ex = p[0], p[1], p[2]
    outdir = os.path.join(dp, "outputs")
    if not os.path.isdir(outdir):
        continue
    fail = None
    kinds = set()
    for f in sorted(x for x in os.listdir(outdir) if x.endswith(".out")):
        exp_p = os.path.join(root, "tests", lab, ex, f)
        if not os.path.exists(exp_p):
            continue
        got, exp = open(os.path.join(outdir, f), errors="replace").read(), open(exp_p, errors="replace").read()
        k = "pass" if got == exp else "ws" if norm_ws(got) == norm_ws(exp) else "extra" if norm_ws(exp) in norm_ws(got) else "wrong"
        kinds.add(k)
        if k == "wrong" and fail is None:
            inp = open(os.path.join(root, "tests", lab, ex, f[:-4] + ".in"), errors="replace").read()
            fail = {"input": inp[:300], "expected": exp[:300], "actual": got[:300]}
    if "wrong" not in kinds:
        continue  # 출력 형식 문제는 규칙으로 처리하므로 LLM 평가에서 뺀다
    code = open(os.path.join(dp, os.path.basename(dp) + ".c"), errors="replace").read().rstrip("\n")
    lines = sorted({int(x) for x in re.findall(r"\d+", fl.group(1))})
    n_lines = code.count("\n") + 1
    lines = [l for l in lines if 1 <= l <= n_lines]
    if not lines:
        continue
    cases.append({"id": os.path.basename(dp), "year": year, "ex": f"{lab}/{ex}", "code": code, "n_lines": n_lines,
                  "faulty_lines": lines, "fault_types": [s.strip() for s in ft.group(1).split(",") if s.strip()],
                  "task": description(lab, ex), "fail": fail})
json.dump(cases, open(out, "w", encoding="utf-8"), ensure_ascii=False)
import statistics
nonblank = [sum(1 for l in c["code"].split("\n") if l.strip() and l.strip() not in "{}") for c in cases]
rand = statistics.mean(len(c["faulty_lines"]) / max(nb, 1) for c, nb in zip(cases, nonblank))
print(f"사례 {len(cases)}개, 과제 {len({c['ex'] for c in cases})}개, 코드 줄 수 중앙값 {sorted(c['n_lines'] for c in cases)[len(cases)//2]}, 결함 줄 1개 {sum(len(c['faulty_lines']) == 1 for c in cases)}개")
print(f"무작위로 한 줄 고를 때 맞을 확률(빈 줄·괄호만 있는 줄 제외) 평균 {rand:.1%}")
print("과제 설명 예:", cases[0]["task"][:200].replace("\n", " | "))
print("실패 테스트 예:", json.dumps(cases[0]["fail"], ensure_ascii=False)[:250])

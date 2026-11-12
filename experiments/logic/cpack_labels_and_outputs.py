"""C-Pack-IPAs 의미 오답 분석 두 가지.
1) 사람이 단 결함 라벨(info.md의 fault_types, faulty_lines, suggested_repairs)이 있는 오답 수와 유형 분포
2) 실행 출력(outputs/*.out)과 기대 출력(tests/)을 비교해 출력 형식 문제(공백·줄바꿈, 추가 문구)만 있는 오답 비율
사용법: python3 cpack_labels_and_outputs.py <C-Pack-IPAs 경로>"""
import os, re, sys, collections

root = sys.argv[1]
S = os.path.join(root, "semantically_incorrect_submissions")
norm_ws = lambda s: re.sub(r"\s+", "", s)

types, per, labs, n_info = collections.Counter(), collections.Counter(), collections.Counter(), 0
for dp, dn, fn in os.walk(S):
    if "info.md" in fn:
        t = open(os.path.join(dp, "info.md"), errors="replace").read()
        m = re.search(r"fault_types:\s*\[(.*?)\]", t)
        if m and m.group(1).strip():
            n_info += 1
            ts = [s.strip() for s in m.group(1).split(",") if s.strip()]
            per[len(ts)] += 1; types.update(ts)
            p = os.path.relpath(dp, S).split(os.sep); labs[p[1] + "/" + p[2]] += 1
print(f"[1] 결함 라벨이 있는 오답 {n_info}개, 과제 {len(labs)}개, 결함 수 분포 {dict(sorted(per.items()))}")
for k, v in types.most_common():
    print(f"    {v:4d}  {k}")

res, agree, n = collections.Counter(), collections.Counter(), 0
for dp, dn, fn in os.walk(S):
    if os.path.basename(dp) != "outputs":
        continue
    sub = os.path.dirname(dp); p = os.path.relpath(sub, S).split(os.sep)
    outs = [f for f in fn if f.endswith(".out")]
    if not outs:
        continue
    n += 1; kinds = set()
    for f in outs:
        exp_p = os.path.join(root, "tests", p[1], p[2], f)
        if not os.path.exists(exp_p):
            continue
        got, exp = open(os.path.join(dp, f), errors="replace").read(), open(exp_p, errors="replace").read()
        kinds.add("same" if got == exp else "ws" if norm_ws(got) == norm_ws(exp) else "extra" if norm_ws(exp) in norm_ws(got) else "wrong")
    k = "값이 틀림" if "wrong" in kinds else "정답 출력 + 추가 문구" if "extra" in kinds else "공백·줄바꿈만 다름" if "ws" in kinds else "판단 불가"
    res[k] += 1
    info = os.path.join(sub, "info.md")
    if os.path.exists(info):
        m = re.search(r"fault_types:\s*\[(.*?)\]", open(info, errors="replace").read())
        agree[(k, "Presentation Error" in (m.group(1) if m else ""))] += 1
print(f"[2] 실행 출력이 있는 오답 {n}개")
for k, v in res.most_common():
    print(f"    {v:5d} ({v / n:5.1%})  {k}")
print("    규칙 판정 x 사람 라벨에 Presentation Error 포함 여부:")
for k, v in sorted(agree.items()):
    print("     ", k, v)

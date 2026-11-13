"""'불필요한 출력' 규칙 비교. 옛 규칙: 공백을 지운 기대 출력이 실제 출력의 부분 문자열.
새 규칙: 기대 출력의 줄들이 실제 출력에 순서대로 나타나고(줄 끝에 붙은 경우 포함), 남는 글자에 안내 문구 표시(':' '?' 또는 입력 안내 낱말)가 있을 때만.
C-Pack-IPAs의 사람 라벨(Presentation Error 포함 여부)과 시험 사례 50개로 비교한다.
사용법: python3 extra_rule_check.py <C-Pack-IPAs 경로> <test_cases_v1.json>"""
import os, re, sys, json, collections
root, tc_path = sys.argv[1], sys.argv[2]
S = os.path.join(root, "semantically_incorrect_submissions")
ws = lambda s: re.sub(r"\s+", "", s)
PROMPT = re.compile(r"[:?]|enter|insert|input|type|introduz|digite|insira|valor|number|numero|número|입력|값", re.I)


def old_extra(got, exp):
    return ws(got) != ws(exp) and bool(ws(exp)) and ws(exp) in ws(got)


def new_extra(got, exp):
    if not old_extra(got, exp):
        return False
    el = [l.strip() for l in exp.strip().split("\n") if l.strip()]
    gl = [l.strip() for l in got.strip().split("\n") if l.strip()]
    rest, j = [], 0
    for g in gl:  # 기대 줄을 순서대로 맞춰 가며, 맞지 않는 줄과 줄 앞에 붙은 글자를 남는 글자로 모은다
        if j < len(el) and g.endswith(el[j]):
            rest.append(g[: len(g) - len(el[j])]); j += 1
        else:
            rest.append(g)
    return j == len(el) and bool(PROMPT.search(" ".join(rest)))


agree = collections.Counter()
for dp, dn, fn in os.walk(S):
    if "info.md" not in fn or not os.path.isdir(os.path.join(dp, "outputs")):
        continue
    info = open(os.path.join(dp, "info.md"), errors="replace").read()
    ft = re.search(r"fault_types:\s*\[(.*?)\]", info)
    if not ft:
        continue
    kinds = {t.strip() for t in ft.group(1).split(",") if t.strip()}
    pres_only = bool(kinds) and kinds <= {"Presentation Error", "Incorrect Output"}  # 출력 문구만 고친 라벨
    p = os.path.relpath(dp, S).split(os.sep)
    o = n = False
    for f in os.listdir(os.path.join(dp, "outputs")):
        e = os.path.join(root, "tests", p[1], p[2], f)
        if f.endswith(".out") and os.path.exists(e):
            got, exp = open(os.path.join(dp, "outputs", f), errors="replace").read(), open(e, errors="replace").read()
            o |= old_extra(got, exp); n |= new_extra(got, exp)
    if o:
        agree[("옛 규칙", pres_only)] += 1
    if n:
        agree[("새 규칙", pres_only)] += 1
print("C-Pack-IPAs 라벨 오답 중 '불필요한 출력'으로 판정된 것 (라벨이 출력 문구 수정뿐인지: Presentation Error·Incorrect Output만)")
for r in ("옛 규칙", "새 규칙"):
    print(f"  {r}: {agree[(r, True)] + agree[(r, False)]}개, 그중 출력 문구 수정뿐 {agree[(r, True)]}개")
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "src"))
tcs = json.load(open(tc_path))["cases"]
import subprocess, tempfile
print("시험 사례 50개에서 '불필요한 출력'으로 판정된 것")
for name, f in (("옛 규칙", old_extra), ("새 규칙", new_extra)):
    hit = []
    for t in tcs:
        d = tempfile.mkdtemp(); src = os.path.join(d, "p.c"); exe = os.path.join(d, "p")
        open(src, "w").write(t["code"])
        if subprocess.run(["clang", "-w", "-o", exe, src, "-lm"], capture_output=True).returncode:
            continue
        try:
            got = subprocess.run([exe], input=t["stdin"], capture_output=True, text=True, timeout=2).stdout
        except subprocess.TimeoutExpired:
            continue
        if f(got, t["expected_output"]):
            hit.append(t["id"])
    print(f"  {name}: {hit}")

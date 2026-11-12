"""C-Pack-IPAs에서 같은 학생의 마지막 의미 오답 -> 첫 정답 쌍을 만들고, 고친 내용을 규칙으로 분류한다.
사용법: python3 cpack_pairs.py <C-Pack-IPAs 경로> <출력 jsonl>"""
import os, re, sys, json, difflib, collections

root, out_path = sys.argv[1], sys.argv[2]


def scan(d):
    out = collections.defaultdict(dict)
    for dp, dn, fn in os.walk(os.path.join(root, d)):
        for f in fn:
            m = re.match(r"(ex\d+)-stu_(\d+)-sub_(\d+)\.c$", f)
            if m:
                parts = dp.split(os.sep)
                out[(parts[-3], parts[-2], m.group(1), m.group(2))][int(m.group(3))] = os.path.join(dp, f)
    return out


TOK = re.compile(r'"(?:\\.|[^"\\])*"|[A-Za-z_]\w*|\d+\.\d+|\d+|==|<=|>=|!=|&&|\|\||\+\+|--|\+=|-=|\*=|/=|[^\s\w]', re.ASCII)
CMP = {"<", "<=", ">", ">=", "==", "!="}
ARITH = {"+", "-", "*", "/", "%", "+=", "-=", "*=", "/=", "++", "--"}
LOGIC = {"&&", "||", "!"}


def category(rem, add):
    """바뀐 줄의 토큰 차이로 고친 내용을 대략 분류한다 (우선순위 순)."""
    r, a = TOK.findall(" ".join(rem)), TOK.findall(" ".join(add))
    sm = difflib.SequenceMatcher(None, r, a, autojunk=False)
    gone, new = [], []
    for op, i1, i2, j1, j2 in sm.get_opcodes():
        if op != "equal":
            gone += r[i1:i2]; new += a[j1:j2]
    ch = set(gone) | set(new)
    strings_only = ch and all(t.startswith('"') for t in ch)
    if not ch:
        return "공백·순서만 바뀜"
    if strings_only:
        return "출력 문자열·서식 수정"
    if ch & CMP and ch <= CMP | {"(", ")"} | set(re.findall(r"\d+", " ".join(ch))) | {t for t in ch if re.fullmatch(r"[A-Za-z_]\w*", t)}:
        return "비교 연산자·조건 경계 수정"
    if ch & LOGIC:
        return "논리 연산자(&&, ||, !) 수정"
    if any(re.fullmatch(r"\d+(\.\d+)?", t) for t in ch) and len(ch) <= 3:
        return "상수 값 수정"
    if {"for", "while", "do"} & set(new) - set(gone):
        return "반복문 추가"
    if {"if", "else"} & set(new) - set(gone):
        return "조건문 추가"
    if ch & {"int", "float", "double", "long", "char", "unsigned"}:
        return "자료형·형 변환 수정"
    if ch & ARITH:
        return "계산식 수정"
    if ch & {"printf", "scanf", "putchar", "getchar", "puts"}:
        return "입출력 호출 수정"
    return "기타 구조 변경"


C, S = scan("correct_submissions"), scan("semantically_incorrect_submissions")
rows = []
for k in S:
    if k not in C:
        continue
    for c in sorted(C[k]):
        before = [s for s in S[k] if s < c]
        if before:
            s = max(before)
            a = open(S[k][s], errors="replace").read().splitlines()
            b = open(C[k][c], errors="replace").read().splitlines()
            diff = [l for l in difflib.unified_diff(a, b, n=0, lineterm="") if l[:1] in "+-" and not l.startswith(("+++", "---"))]
            rem = [l[1:].strip() for l in diff if l[0] == "-"]
            add = [l[1:].strip() for l in diff if l[0] == "+"]
            rows.append({"year": k[0], "lab": k[1], "ex": k[2], "stu": k[3], "wrong_sub": s, "fix_sub": c,
                         "wrong_path": os.path.relpath(S[k][s], root), "fix_path": os.path.relpath(C[k][c], root),
                         "changed_lines": len(diff), "removed": rem, "added": add, "category": category(rem, add)})
            break
with open(out_path, "w", encoding="utf-8") as f:
    for r in rows:
        f.write(json.dumps(r, ensure_ascii=False) + "\n")
cat = collections.Counter(r["category"] for r in rows)
print("쌍", len(rows))
for k, v in cat.most_common():
    small = sum(1 for r in rows if r["category"] == k and r["changed_lines"] <= 4)
    print(f"  {v:4d} ({v / len(rows):5.1%})  {k}  | 4줄 이하 {small}")
ex = collections.Counter((r["lab"], r["ex"]) for r in rows)
print("쌍이 있는 과제", len(ex), "| 과제당 쌍 중앙값", sorted(ex.values())[len(ex) // 2], "| 최대", max(ex.values()))

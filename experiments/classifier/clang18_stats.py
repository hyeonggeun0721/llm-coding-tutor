"""개선 3번: TEGCER 전체를 clang 18로 다시 컴파일한 결과(recompile_clang18.py)를 원래 데이터의 clang 메시지와 비교한다.
- 첫 오류의 줄 번호·메시지 틀이 같은 비율 (예전 500개 표본: 88.8%)
- 분류기 입력(가리킨 줄 + 윗줄 + 메시지 3개)이 바뀌는 행 비율, 유형별로 많이 바뀐 메시지
사용법: python3 experiments/classifier/clang18_stats.py <dataset.csv> <tegcer_clang18.jsonl> results/classifier/clang18_stats.txt"""
import sys, csv, json, re, collections

csv.field_size_limit(10**9)
rows = list(csv.DictReader(open(sys.argv[1], newline="", encoding="utf-8", errors="replace")))
new = {}
for l in open(sys.argv[2], encoding="utf-8"):
    d = json.loads(l)
    new[d["i"]] = d["stderr"]
ERR = re.compile(r"^[^\n:]*:(\d+):\d+: error: (.*)$", re.M)
KEEP = {"if", "else", "for", "while", "do", "switch", "case", "return", "break", "continue", "struct", "main"}


def template(msg):
    msg = re.sub(r"'([^']*)'", lambda m: f"'{m.group(1)}'" if (m.group(1) in KEEP or re.fullmatch(r"[^\w\s]{1,3}", m.group(1))) else "'X'", msg)
    msg = re.sub(r"\(aka [^)]*\)", "", msg)
    return re.sub(r"\d+", "N", msg).strip()


c = collections.Counter()
changed = collections.Counter()
L = []
for i, r in enumerate(rows):
    o = ERR.findall(r["errorClang"])
    if not o:
        continue
    c["원래 오류 있음"] += 1
    n = ERR.findall(new.get(i, ""))
    if not n:
        c["clang 18에서 오류 없음(경고만이거나 통과)"] += 1
        continue
    same_line = o[0][0] == n[0][0]
    same_tpl = template(o[0][1]) == template(n[0][1])
    c["첫 오류 줄 같음"] += same_line
    c["첫 오류 메시지 틀 같음"] += same_tpl
    c["둘 다 같음"] += same_line and same_tpl
    c["메시지 3개 모두 같음"] += [template(m) for _, m in o[:3]] == [template(m) for _, m in n[:3]]
    if not same_tpl:
        changed[(template(o[0][1]), template(n[0][1]))] += 1
tot = c["원래 오류 있음"]
L.append(f"TEGCER {len(rows)}행 중 원래 clang 오류가 있는 행 {tot}개")
for k in ("clang 18에서 오류 없음(경고만이거나 통과)", "첫 오류 줄 같음", "첫 오류 메시지 틀 같음", "둘 다 같음", "메시지 3개 모두 같음"):
    L.append(f"- {k}: {c[k]} ({c[k] / tot:.1%})")
L.append("\n가장 많이 바뀐 첫 메시지 틀 (원래 → clang 18)")
for (a, b), k in changed.most_common(15):
    L.append(f"- {k}회: {a}  →  {b}")
open(sys.argv[3], "w", encoding="utf-8").write("\n".join(L) + "\n")
print("\n".join(L))

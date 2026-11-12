"""분류기는 TEGCER의 Clang 메시지(2015년 무렵)로 학습했다. 실행 시 컴파일러가 내는 첫 오류 메시지 틀이 학습 데이터와 같은지 본다.
시험 분할에서 무작위 500개를 지금의 clang과 gcc로 다시 컴파일해, 첫 오류의 줄과 메시지 틀이 데이터의 것과 같은 비율을 센다.
사용법: python3 compiler_message_match.py <dataset.csv> <임시 폴더>"""
import sys, os, csv, re, subprocess, random, collections
sys.path.insert(0, os.path.dirname(__file__))
csv.field_size_limit(10**9)
rows = list(csv.DictReader(open(sys.argv[1], newline="", encoding="utf-8", errors="replace")))
tmp = sys.argv[2]
CLANG = re.compile(r"^[^\n:]*:(\d+):\d+: error: (.*)$", re.M)
KEEP = {"if", "else", "for", "while", "do", "switch", "case", "return", "break", "continue", "struct", "main"}


def template(msg):
    msg = re.sub(r"'([^']*)'", lambda m: f"'{m.group(1)}'" if (m.group(1) in KEEP or re.fullmatch(r"[^\w\s]{1,3}", m.group(1))) else "'X'", msg)
    msg = msg.replace("‘", "'").replace("’", "'")
    msg = re.sub(r"\(aka [^)]*\)", "", msg)
    return re.sub(r"\d+", "N", msg).strip()


def first_error(cmd, path):
    out = subprocess.run(cmd + [path], capture_output=True, text=True, timeout=20).stderr
    out = out.replace("‘", "'").replace("’", "'")
    m = CLANG.search(out)
    return (int(m.group(1)), template(m.group(2))) if m else (None, None)


random.seed(0)
sample = [r for r in random.sample(rows, 700) if CLANG.search(r["errorClang"])][:500]
res = collections.Counter()
diff = collections.Counter()
for k, r in enumerate(sample):
    p = os.path.join(tmp, f"s{k}.c")
    open(p, "w").write(r["sourceText"])
    m = CLANG.search(r["errorClang"])
    ref = (int(m.group(1)), template(m.group(2)))
    for name, cmd in (("clang", ["clang", "-fsyntax-only", "-w"]), ("gcc", ["gcc", "-fsyntax-only", "-w"])):
        got = first_error(cmd, p)
        res[(name, "line")] += got[0] == ref[0]
        res[(name, "tmpl")] += got[1] == ref[1]
        res[(name, "none")] += got[0] is None
        if name == "gcc" and got[1] != ref[1] and got[1]:
            diff[(ref[1], got[1])] += 1
n = len(sample)
print(f"표본 {n}개 (TEGCER 무작위)")
for name in ("clang", "gcc"):
    print(f"{name}: 첫 오류 줄 같음 {res[(name, 'line')] / n:.1%} | 메시지 틀 같음 {res[(name, 'tmpl')] / n:.1%} | 오류 없음 {res[(name, 'none')] / n:.1%}")
print("gcc 메시지가 다른 예 (데이터의 clang 틀 → gcc 틀):")
for (a, b), c in diff.most_common(8):
    print(f"  {c}회 | {a} → {b}")

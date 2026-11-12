"""C-Pack-IPAs(Orvalho 외, APR 2024, MIT) 구성 분석: 제출 수, 같은 학생의 오답→정답 쌍, 출력 형식 문제로 보이는 오답 비율.
사용법: python3 cpack_stats.py <C-Pack-IPAs 저장소 경로>"""
import os, re, sys, collections, difflib

root = sys.argv[1]


def scan(d):
    out = collections.defaultdict(dict)  # (year, lab, ex, stu) -> {sub 번호: 경로}
    for dp, dn, fn in os.walk(os.path.join(root, d)):
        for f in fn:
            m = re.match(r"(ex\d+)-stu_(\d+)-sub_(\d+)\.c$", f)
            if m:
                parts = dp.split(os.sep)
                out[(parts[-3], parts[-2], m.group(1), m.group(2))][int(m.group(3))] = os.path.join(dp, f)
    return out


C, S, X = scan("correct_submissions"), scan("semantically_incorrect_submissions"), scan("syntactically_incorrect_submissions")
n = lambda D: sum(len(v) for v in D.values())
print(f"정답 {n(C)}, 의미 오답(컴파일 성공·테스트 실패) {n(S)}, 문법 오답(컴파일 실패) {n(X)}")
print("학생 수(연도별 구분):", len({(k[0], k[3]) for k in list(C) + list(S) + list(X)}), "| 연도:", sorted({k[0] for k in C}))
ex = collections.Counter((k[1], k[2]) for k in S for _ in S[k])
vals = sorted(ex.values())
print(f"의미 오답이 있는 과제 {len(ex)}개, 과제당 최소/중앙/최대 {vals[0]}/{vals[len(vals)//2]}/{vals[-1]}")

pairs = []
for k in S:
    if k not in C:
        continue
    for c in sorted(C[k]):
        before = [s for s in S[k] if s < c]
        if before:
            pairs.append((k, max(before), c))
            break
sizes = []
for k, s, c in pairs:
    a = open(S[k][s], errors="replace").read().splitlines()
    b = open(C[k][c], errors="replace").read().splitlines()
    sizes.append(sum(1 for l in difflib.unified_diff(a, b, n=0) if l[:1] in "+-" and not l.startswith(("+++", "---"))))
sizes.sort()
print(f"같은 학생의 마지막 의미 오답 → 첫 정답 쌍 {len(sizes)}개, 바뀐 줄 수 중앙값 {sizes[len(sizes)//2]}, 4줄 이하 {sum(x <= 4 for x in sizes)}개")

# 첫 scanf 앞에 printf로 안내 문구를 찍는 오답: 출력 형식 때문에 테스트에서 떨어졌을 가능성이 큼
prompt = 0
for k in S:
    for s, p in S[k].items():
        src = open(p, errors="replace").read()
        i = src.find("scanf")
        if i > 0 and re.search(r'printf\s*\(\s*"[^"%]*[A-Za-z]{3}', src[:i]):
            prompt += 1
print(f"첫 scanf 앞에 안내 문구 printf가 있는 의미 오답: {prompt}/{n(S)} ({prompt / n(S):.1%})")

"""후배 실험 분석 (docs/user_study/protocol.md의 분석 계획을 그대로 구현, 결과를 보기 전에 작성).
사용법: python3 analyze_user_study.py <record_sheet.csv>"""
import sys, csv
from math import comb
from scipy.stats import wilcoxon

rows = [r for r in csv.DictReader(open(sys.argv[1], encoding="utf-8-sig")) if r["1차 해결(Y/N)"].strip()]
print(f"기록된 참가자 {len(rows)}명")


def by_tool(r, field, cast):
    """참가자 한 명의 (튜터 값, ChatGPT 값)"""
    v = {r[f"{k}차 도구"]: cast(r[f"{k}차 {field}"]) for k in (1, 2)}
    return v["튜터"], v["ChatGPT"]


yn = lambda s: s.strip().upper() == "Y"
num = lambda s: float(s)


def sign_test(pairs):
    a = sum(t and not g for t, g in pairs); b = sum(g and not t for t, g in pairs)
    k, m = min(a, b), a + b
    return a, b, (min(1.0, 2 * sum(comb(m, j) for j in range(k + 1)) / 2 ** m) if m else 1.0)


def wil(pairs, name):
    d = [t - g for t, g in pairs]
    if all(x == 0 for x in d):
        print(f"  {name}: 차이 없음"); return
    st = wilcoxon([t for t, _ in pairs], [g for _, g in pairs], zero_method="wilcox")
    n = sum(x != 0 for x in d)
    # 효과 크기 r = Z / sqrt(n), Z는 정규 근사
    mu, sd = n * (n + 1) / 4, (n * (n + 1) * (2 * n + 1) / 24) ** 0.5
    r = abs(st.statistic - mu) / sd / n ** 0.5
    mt = sorted(t for t, _ in pairs)[len(pairs) // 2]; mg = sorted(g for _, g in pairs)[len(pairs) // 2]
    print(f"  {name}: 중앙값 튜터 {mt} / ChatGPT {mg}, 윌콕슨 p = {st.pvalue:.3f}, r = {r:.2f}")


print("[주 지표] 전이 문제")
a, b, p = sign_test([by_tool(r, "전이 해결(Y/N)", yn) for r in rows])
print(f"  해결: 튜터 쪽만 {a}명, ChatGPT 쪽만 {b}명, 부호 검정 p = {p:.3f}")
wil([by_tool(r, "전이 시간(초, 최대 240)", num) for r in rows], "시간(초)")
wil([by_tool(r, "전이 설명(0~2)", num) for r in rows], "설명 점수")
print("[보조 지표] 본 문제")
a, b, p = sign_test([by_tool(r, "해결(Y/N)", yn) for r in rows])
print(f"  해결: 튜터 쪽만 {a}명, ChatGPT 쪽만 {b}명, p = {p:.3f}")
wil([by_tool(r, "해결 시간(초, 최대 600)", num) for r in rows], "시간(초)")
for q in ("이해 쉬움(1~5)", "스스로 고친 느낌(1~5)", "혼자 고칠 자신감(1~5)"):
    wil([by_tool(r, q, num) for r in rows], "설문 " + q)
pref = [r["다음에 쓰고 싶은 도구(튜터/ChatGPT/상관없음)"].strip() for r in rows]
print("  선호:", {k: pref.count(k) for k in set(pref)})
print("[확인] 전이 문제 난이도, 순서 효과")
for t in ("P2", "Q2"):
    s = [yn(r[f"{k}차 전이 해결(Y/N)"]) for r in rows for k in (1, 2) if r[f"{k}차 본 문제"] + "2" == t]
    print(f"  {t} 해결률 {sum(s)}/{len(s)}")
for first in ("튜터", "ChatGPT"):
    sub = [r for r in rows if r["1차 도구"] == first]
    pairs = [by_tool(r, "전이 해결(Y/N)", yn) for r in sub]
    print(f"  {first} 먼저({len(sub)}명): 전이 해결 튜터 {sum(t for t, _ in pairs)} / ChatGPT {sum(g for _, g in pairs)}")

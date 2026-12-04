"""후배 실험(웹 화면) 기록 분석 — 2026-12-04 이완석(Claude).
입력: 웹 화면 기록(jsonl, 참가자 10명을 이어 붙인 파일) + 배정표.
사용: python3 analyze_web_logs.py <전체.jsonl> [출력 폴더]
결과: 참가자별 표(csv)와 요약(md). 분석 계획은 docs/user_study/protocol.md "분석 계획"을 따른다.

기록 정리 규칙 (원본은 고치지 않고 여기서만 적용):
- 단계마다 '다음 문제로'(진행자가 넘김)로 끝난 시도는 재시작으로 보고 버리고, 그 뒤 첫 번째 정상 종료를 쓴다 (P04).
- 같은 단계가 두 번 종료되면 첫 번째를 쓴다 (P09 2차 전이 중복).
- 설문: 사전 질문은 마지막 것(재시작 뒤), 나머지는 첫 번째 것.
- 못 풀면 시간은 제한 시간(본 문제 600초, 전이 문제 240초)으로 둔다.
"""
import csv, json, os, sys, statistics
from collections import defaultdict
from scipy.stats import binomtest, wilcoxon

HERE = os.path.dirname(os.path.abspath(__file__))
ASSIGN = os.path.join(HERE, "..", "user_study", "assignment.csv")
LIMIT = {"본": 600, "전이": 240}
PHASES = ["1차 본 문제", "1차 전이 문제", "2차 본 문제", "2차 전이 문제"]


def load(path):
    ev = [json.loads(l) for l in open(path, encoding="utf-8") if l.strip()]
    by = defaultdict(list)
    for e in ev:
        by[e["participant"]].append(e)
    return by


def assignment():
    rows = list(csv.DictReader(open(ASSIGN, encoding="utf-8-sig")))
    return {r["참가자"]: r for r in rows}


def summarize(events, plan):
    out = {"참가자": events[0]["participant"]}
    for ph in PHASES:
        ends = [e for e in events if e["event"] == "end" and e["phase"] == ph]
        valid = [e for e in ends if e["reason"] != "다음 문제로"]
        e = valid[0] if valid else None
        kind = "본" if "본" in ph else "전이"
        rnd = ph[:2]
        tool = plan[f"{rnd} 도구"]
        key = f"{rnd}{kind}"
        solved = bool(e and e["reason"] == "해결")
        out[f"{key}_문제"] = e["problem"] if e else ""
        out[f"{key}_도구"] = tool if kind == "본" else f"{tool} 뒤"
        out[f"{key}_해결"] = int(solved)
        out[f"{key}_시간"] = round(e["solved_sec"], 1) if solved else LIMIT[kind]
        out[f"{key}_실행"] = e["n_runs"] if e else ""
        out[f"{key}_힌트"] = e["n_hints"] if e else ""
        out[f"{key}_최고단계"] = e["max_level"] if e else ""
        out[f"{key}_재시작"] = len(ends) - len(valid) + max(0, len(valid) - 1)
    sv = [e for e in events if e["event"] == "survey"]
    pre = [e for e in sv if e["kind"] == "pre"]
    if pre:
        a = pre[-1]["answers"]
        out["C 기간(개월)"] = a.get("C 공부 기간(개월)")
        out["AI 사용(1~5)"] = a.get("AI 도구 사용 빈도(1~5)")
    for k in ("round1", "round2"):
        s = [e for e in sv if e["kind"] == k]
        if s:
            t = s[0]["tool"]
            for q, v in s[0]["answers"].items():
                out[f"설문_{t}_{q}"] = v
    fin = [e for e in sv if e["kind"] == "final"]
    if fin:
        for q, v in fin[0]["answers"].items():
            out[f"마지막_{q}"] = v
    return out


def by_tool(row, metric):
    """참가자 한 명의 (튜터, ChatGPT) 값. metric 예: '본_해결', '전이_시간'."""
    kind, m = metric.split("_")
    vals = {}
    for rnd in ("1차", "2차"):
        tool = row[f"{rnd}본_도구"]
        vals[tool] = row[f"{rnd}{kind}_{m}"]
    return vals["튜터"], vals["ChatGPT"]


def mcnemar(pairs):
    b = sum(1 for t, c in pairs if t == 1 and c == 0)
    c_ = sum(1 for t, c in pairs if t == 0 and c == 1)
    p = binomtest(b, b + c_, 0.5).pvalue if b + c_ else 1.0
    return b, c_, p


def wil(pairs):
    d = [t - c for t, c in pairs]
    nz = [x for x in d if x != 0]
    if len(nz) < 1:
        return None, 1.0, 0.0
    res = wilcoxon([t for t, c in pairs], [c for t, c in pairs], zero_method="wilcox")
    n = len(nz)
    # 효과 크기 r = Z / sqrt(n), Z는 정규 근사
    mu = n * (n + 1) / 4
    sd = (n * (n + 1) * (2 * n + 1) / 24) ** 0.5
    ranks = sorted(range(n), key=lambda i: abs(nz[i]))
    # scipy 통계량은 작은 쪽 순위합이므로 정규근사로 Z 계산
    z = (res.statistic - mu) / sd if sd else 0.0
    return res.statistic, res.pvalue, abs(z) / (n ** 0.5)


def main(path, outdir):
    by = load(path)
    plan = assignment()
    rows = [summarize(by[p], plan[p]) for p in sorted(by)]
    os.makedirs(outdir, exist_ok=True)
    cols = []
    for r in rows:
        for k in r:
            if k not in cols:
                cols.append(k)
    with open(os.path.join(outdir, "participants.csv"), "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        w.writerows(rows)

    L = []
    n = len(rows)
    L.append(f"# 후배 실험 결과 (웹 화면 기록, {n}명)\n")
    L.append("분석 스크립트: `experiments/user_study_analysis/analyze_web_logs.py`. 참가자별 표: `participants.csv`.\n")
    months = [r.get("C 기간(개월)") for r in rows if isinstance(r.get("C 기간(개월)"), (int, float))]
    ai = [r.get("AI 사용(1~5)") for r in rows if isinstance(r.get("AI 사용(1~5)"), (int, float))]
    L.append("## 참가자")
    L.append(f"- C 공부 기간: 중앙값 {statistics.median(months)}개월 (범위 {min(months)}~{max(months)})" if months else "- C 공부 기간: 응답 없음")
    L.append(f"- AI 도구 사용 빈도(1~5): 중앙값 {statistics.median(ai)}" if ai else "")
    restarts = [r["참가자"] + ":" + k.split("_")[0] for r in rows for k in r if k.endswith("_재시작") and r[k]]
    L.append(f"- 기록 정리: 재시작·중복 단계 {', '.join(restarts) or '없음'} (규칙은 스크립트 머리말)\n")

    L.append("## 1. 주 지표: 전이 문제 (도구 없이 4분)")
    pt = [by_tool(r, "전이_해결") for r in rows]
    b, c, p = mcnemar(pt)
    st = sum(t for t, _ in pt); sc = sum(c_ for _, c_ in pt)
    L.append("| | 튜터 뒤 | ChatGPT 뒤 |\n|---|---|---|")
    L.append(f"| 해결 | {st}/{n} | {sc}/{n} |")
    tt = [by_tool(r, "전이_시간") for r in rows]
    L.append(f"| 시간 중앙값(초, 못 풀면 240) | {statistics.median(t for t, _ in tt):.1f} | {statistics.median(c_ for _, c_ in tt):.1f} |")
    _, pw, rr = wil(tt)
    L.append(f"\n- 해결 여부 McNemar 정확 검정: 튜터 뒤만 해결 {b}명, ChatGPT 뒤만 해결 {c}명, p = {p:.3f}")
    L.append(f"- 시간 윌콕슨 부호 순위 검정: p = {pw:.3f}, 효과 크기 r = {rr:.2f}\n")

    L.append("## 2. 보조 지표: 본 문제 (도구 사용, 10분)")
    pm = [by_tool(r, "본_해결") for r in rows]
    b, c, p = mcnemar(pm)
    tm = [by_tool(r, "본_시간") for r in rows]
    _, pw, rr = wil(tm)
    L.append("| | 튜터 | ChatGPT |\n|---|---|---|")
    L.append(f"| 해결 | {sum(t for t,_ in pm)}/{n} | {sum(c_ for _,c_ in pm)}/{n} |")
    L.append(f"| 시간 중앙값(초, 못 풀면 600) | {statistics.median(t for t,_ in tm):.1f} | {statistics.median(c_ for _,c_ in tm):.1f} |")
    L.append(f"\n- 해결 McNemar p = {p:.3f}, 시간 윌콕슨 p = {pw:.3f}, r = {rr:.2f}\n")

    L.append("## 3. 튜터 힌트 사용")
    hints = []
    for r in rows:
        for rnd in ("1차", "2차"):
            if r[f"{rnd}본_도구"] == "튜터":
                hints.append((r["참가자"], r[f"{rnd}본_힌트"], r[f"{rnd}본_최고단계"], r[f"{rnd}본_해결"], r[f"{rnd}본_시간"]))
    used = [h for h in hints if h[1]]
    L.append(f"- 힌트를 한 번이라도 쓴 사람: {len(used)}/{n}명")
    L.append("| 참가자 | 힌트 수 | 최고 단계 | 본 문제 | 시간(초) |\n|---|---|---|---|---|")
    for h in hints:
        L.append(f"| {h[0]} | {h[1]} | {h[2]} | {'해결' if h[3] else '시간 종료'} | {h[4]} |")
    L.append("")

    L.append("## 4. 설문 (1~5, 짝지은 윌콕슨)")
    qs = ["이해 쉬움", "스스로 고친 느낌", "혼자 고칠 자신감"]
    L.append("| 문항 | 튜터 중앙값 | ChatGPT 중앙값 | p |\n|---|---|---|---|")
    for q in qs:
        pr = [(r.get(f"설문_튜터_{q}"), r.get(f"설문_ChatGPT_{q}")) for r in rows]
        pr = [(a, b_) for a, b_ in pr if isinstance(a, (int, float)) and isinstance(b_, (int, float))]
        _, pq, _ = wil(pr)
        L.append(f"| {q} | {statistics.median(a for a,_ in pr)} | {statistics.median(b_ for _,b_ in pr)} | {pq:.3f} |")
    pref = defaultdict(int)
    for r in rows:
        pref[r.get("마지막_다음에 쓰고 싶은 도구", "응답 없음")] += 1
    L.append("\n- 다음에 쓰고 싶은 도구: " + ", ".join(f"{k} {v}명" for k, v in sorted(pref.items(), key=lambda x: -x[1])) + "\n")

    L.append("## 5. 확인 항목")
    for prob in ("P2", "Q2"):
        s = [r[f"{rnd}전이_해결"] for r in rows for rnd in ("1차", "2차") if r[f"{rnd}전이_문제"] == prob]
        L.append(f"- 전이 문제 {prob} 해결률: {sum(s)}/{len(s)}")
    for first in ("튜터", "ChatGPT"):
        g = [r for r in rows if r["1차본_도구"] == first]
        s = sum(r["1차전이_해결"] + r["2차전이_해결"] for r in g)
        L.append(f"- {first}를 먼저 쓴 {len(g)}명의 전이 해결 합계: {s}/{2*len(g)}")
    fast = [f"{r['참가자']} {rnd}본 {r[f'{rnd}본_시간']}초" for r in rows for rnd in ("1차", "2차") if r[f"{rnd}본_해결"] and r[f"{rnd}본_시간"] < 20]
    L.append(f"- 본 문제(버그 2개)를 20초 안에 해결: {', '.join(fast) or '없음'} (붙여넣기 가능성, 해석 때 표시)")
    L.append("\n## 6. 자유 응답")
    for r in rows:
        bits = [f"{k.replace('마지막_','')}: {r[k]}" for k in r if k.startswith("마지막_") and k != "마지막_다음에 쓰고 싶은 도구" and str(r[k]).strip()]
        if bits:
            L.append(f"- {r['참가자']}: " + " / ".join(bits))
    open(os.path.join(outdir, "user_study_results.md"), "w", encoding="utf-8").write("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else os.path.join(HERE, "..", "..", "results", "user_study"))

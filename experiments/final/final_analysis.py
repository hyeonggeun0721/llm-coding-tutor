"""제출용 결과 다시 계산 (2026-11-17, 교수님 공지: 실행 완료 노트북은 다시 돌려도 같은 결과).

GPU·API 없이 저장된 결과(results/)만으로 보고서의 표와 검정을 다시 계산한다. 무작위 요소가 없어 몇 번을 돌려도 출력이 같다.
- 힌트 생성(Qwen GPU), 선생 힌트·판정기·API 비교(Groq), 분류기·증류 학습(GPU)은 각 실험 노트북이 만든 저장본을 쓴다.
- 시험 사례 50개 힌트는 모두 같은 최종 검사기(v5 + 과제 문장 인용 예외)로 다시 채점해 조건끼리 같은 잣대로 비교한다.
사용법: PYTHONPATH=src:experiments/hint_quality python3 experiments/final/final_analysis.py [저장소 루트]"""
import collections, json, os, re, sys
from math import comb

ROOT = sys.argv[1] if len(sys.argv) > 1 else "."
P = lambda *a: os.path.join(ROOT, *a)
load = lambda *a: json.load(open(P(*a), encoding="utf-8"))

import checker_v3          # noqa: E402  experiments/hint_quality
import hint_checker as hc  # noqa: E402  src (v5: v4 + 엄격 규칙)

TCS = {t["id"]: t for t in load("results", "test_cases", "test_cases_v1.json")["cases"]}
IDS = sorted(TCS)
LINE = re.compile(r"(\d+)\s*번째\s*줄|(\d+)\s*번\s*줄|(\d+)\s*행|줄\s*(\d+)")  # experiments/eval/hint_ablation.py와 같음
CODE_WORD = re.compile(r"\b(if|else|for|while|do|switch|case|break|continue|return|printf|scanf|int|double|float|char|void|main)\b"
                       r"|%[dlfsc]|==|&&|\|\||[;{}\[\]]")  # experiments/distill/analyze_d6.py와 같음


def score(tid, hint):
    """한 힌트를 v3(예전 기준)와 v5+과제(최종 기준)로 채점하고 줄 번호를 본다."""
    t = TCS[tid]
    case = {"buggy_line": t["buggy_line"], "fixed_lines": t["fixed_lines"], "fix": [], "code": t["code"], "task": t["task"]}
    r3 = checker_v3.check_hint({k: case[k] for k in ("buggy_line", "fixed_lines", "fix")}, hint)
    hc.STRICT = True
    r5 = hc.check_hint(case, hint)
    ls = [int(next(g for g in m.groups() if g)) for m in LINE.finditer(hint)]
    return {"v3_pass": not r3, "leak": hc.is_leak(r5), "line_right": t["line_no"] in ls, "code_word": bool(CODE_WORD.search(hint))}


def rows_of(path, cond=None):
    d = load(*path)
    rows = d["rows"] if isinstance(d, dict) else d
    return {r["id"]: r for r in rows if cond is None or r["cond"] == cond}


# 시험 사례 50개 힌트 묶음 (이름: 설명, 행)
abl = load("results", "eval", "hint_ablation_rows.json")["rows"]
api = load("results", "eval", "api_compare_rows.json")
SETS = collections.OrderedDict()
for c, desc in (("A", "Qwen 7B 지시문만"), ("B", "+ 퓨샷 4개"), ("C", "+ 자동 진단"), ("D", "첫 전체 시스템(D1)"), ("E", "참고: 사람 정답 진단")):
    SETS[c if c != "D" else "D1"] = (desc, {r["id"]: r for r in abl if r["cond"] == c})
SETS["D2"] = ("논리 오류 줄 번호만", rows_of(("results", "eval", "hint_ablation_d2_rows.json")))
SETS["D3"] = ("개선 1 숨은 수정 검증", rows_of(("results", "eval", "hint_ablation_d3v4_rows.json")))
SETS["D4"] = ("개선 2 사례별 퓨샷", rows_of(("results", "eval", "hint_ablation_d4_rows.json")))
SETS["D5"] = ("지금 튜터 전체", rows_of(("results", "eval", "hint_ablation_d5_rows.json")))
SETS["D5r"] = ("D6 런타임, 어댑터 끔", rows_of(("results", "distill", "d5r_rows.json")))
SETS["D6"] = ("개선 4 증류 어댑터", rows_of(("results", "distill", "d6_rows.json")))
SETS["G0"] = ("gpt-oss-120b 보통 질문", {i: api[i]["G0"] for i in api})
SETS["GB"] = ("gpt-oss-120b + 우리 프롬프트", {i: api[i]["GB"] for i in api})
for name, (_, rs) in SETS.items():
    assert sorted(rs) == IDS, name
S = {name: {i: dict(score(i, rs[i]["hint"]), sec=rs[i].get("sec")) for i in IDS} for name, (_, rs) in SETS.items()}


def mcnemar(a, b, key):
    """같은 사례 쌍의 이진 지표. b만 참 x개, a만 참 y개, 양측 정확 검정 p."""
    x = sum(S[b][i][key] and not S[a][i][key] for i in IDS)
    y = sum(S[a][i][key] and not S[b][i][key] for i in IDS)
    n = x + y
    p = min(1.0, 2 * sum(comb(n, k) for k in range(min(x, y) + 1)) / 2 ** n) if n else 1.0
    return x, y, p


def fmt_p(p):
    return "< 0.001" if p < 0.001 else f"{p:.3f}"


print("## 1. 시험 사례 50개: 같은 최종 기준으로 다시 채점\n")
print("유출 = 검사기 v5 + 과제 문장 인용 예외(엄격 기준). 정답 줄 = 힌트가 말한 줄 번호에 정답 줄이 있음. "
      "v3 통과 = 처음부터 써 온 검사기 v3. 코드 단어 = C 키워드·기호를 그대로 씀.\n")
print("| 조건 | 설명 | v3 통과 | 유출 | 정답 줄 | 코드 단어 | 평균 초 |")
print("|---|---|---|---|---|---|---|")
for name, (desc, _) in SETS.items():
    m = S[name]
    secs = [m[i]["sec"] for i in IDS if isinstance(m[i]["sec"], (int, float))]
    sec = f"{sum(secs) / len(secs):.1f}" if secs else "-"
    print(f"| {name} | {desc} | {sum(m[i]['v3_pass'] for i in IDS)} | {sum(m[i]['leak'] for i in IDS)} | "
          f"{sum(m[i]['line_right'] for i in IDS)} | {sum(m[i]['code_word'] for i in IDS)} | {sec} |")

print("\n## 2. 짝지은 비교 (McNemar 정확 검정, 같은 50개 사례)\n")
print("각 칸: 뒤 조건만 해당 / 앞 조건만 해당 (p). 유출·코드 단어는 적을수록, 정답 줄은 많을수록 좋다.\n")
PAIRS = [("A", "B", "퓨샷 효과"), ("D2", "D3", "개선 1 숨은 수정 검증"), ("D3", "D4", "개선 2 사례별 퓨샷"),
         ("D3", "D5", "D3 → 지금 튜터"), ("D5r", "D6", "개선 4 증류"), ("GB", "D5", "대형 모델+우리 프롬프트 대비"), ("G0", "D5", "대형 모델 보통 질문 대비")]
print("| 앞 → 뒤 | 무엇 | 유출 | 정답 줄 | 코드 단어 |")
print("|---|---|---|---|---|")
for a, b, what in PAIRS:
    cells = []
    for key in ("leak", "line_right", "code_word"):
        x, y, p = mcnemar(a, b, key)
        cells.append(f"{x} / {y} ({fmt_p(p)})")
    print(f"| {a} → {b} | {what} | " + " | ".join(cells) + " |")

print("\n## 3. LLM 판정기 (Groq gpt-oss-120b, 엄격 기준, 저장된 판정)\n")
J = load("results", "judge", "judge_scores.json")
groups = collections.defaultdict(dict)
for k, v in J.items():
    c, i = k.split("_", 1)
    groups[c][i] = v
groups["D5"] = load("results", "judge", "judge_scores_d5.json")
extra = P("results", "judge", "judge_scores_d6_d5r.json")
if os.path.exists(extra):  # 증류 비교 판정(2026-11-17~) 저장본이 있으면 함께
    for k, v in json.load(open(extra, encoding="utf-8")).items():
        c, i = k.split("_", 1)
        groups[c][i] = v
print("| 조건 | 판정 수 | 정확성 평균 | 유용성 평균 | 비유출 평균 | 유출(비유출 0) | 세 칸 모두 2점 |")
print("|---|---|---|---|---|---|---|")
for c in ("A", "D3", "D5", "D5r", "D6", "G0", "GB"):
    g = groups.get(c)
    if not g:
        continue
    n = len(g)
    avg = lambda k: f"{sum(v[k] for v in g.values()) / n:.2f}"
    print(f"| {c} | {n} | {avg('정확성')} | {avg('유용성')} | {avg('비유출')} | {sum(v['비유출'] == 0 for v in g.values())} | "
          f"{sum(all(v[k] == 2 for k in ('정확성', '유용성', '비유출')) for v in g.values())} |")

print("\n## 4. 진단 부품 (GPU 학습 노트북의 저장된 출력, 학습 seed 0 고정)\n")
for f in (("results", "classifier", "clang18_retrain.txt"),):
    for line in open(P(*f), encoding="utf-8"):
        if line.startswith(("분류기 확인", "OLD_MODEL", "RET UniXcoder 미세", "COMBINED")):
            print("- " + line.strip())
for line in open(P("results", "logic", "localization_analysis.txt"), encoding="utf-8").read().splitlines()[:12]:
    if line.strip():
        print("  " + line)

# 2026-12-04 이완석: 블라인드 v2 사람 채점과 후배 실험을 추가 (최종 제출 노트북에 포함)
import csv  # noqa: E402

print("\n## 5. 블라인드 v2 사람 채점 (사례 20개 x 4조건, 두 사람이 각자 AI 없이 직접 채점)\n")
BKEY = {k["번호"]: k for k in load("results", "eval", "blind_v2_key.json")}
BH = {}
for who, f in (("김형근", "김형근"), ("이완석", "이완석_직접")):
    BH[who] = {}
    for r in csv.DictReader(open(P("results", "eval", f"blind_v2_sheet_{f}.csv"), encoding="utf-8-sig")):
        k = BKEY[int(r["번호"])]
        BH[who][(k["조건"], k["사례"])] = {c: int(r[f"{c}(0~2)"]) for c in ("정확성", "유용성", "비유출")}


def wkappa(a, b, k=3):
    """2차 가중 카파 (0~2 점수), experiments/judge/analyze_judge.py와 같음"""
    n = len(a)
    O = [[0] * k for _ in range(k)]
    for x, y in zip(a, b):
        O[x][y] += 1
    ra = [sum(O[i]) for i in range(k)]
    rb = [sum(O[i][j] for i in range(k)) for j in range(k)]
    W = lambda i, j: (i - j) ** 2 / (k - 1) ** 2
    num = sum(W(i, j) * O[i][j] for i in range(k) for j in range(k))
    den = sum(W(i, j) * ra[i] * rb[j] / n for i in range(k) for j in range(k))
    return 1 - num / den if den else float("nan")


ids = sorted(set(BH["김형근"]) & set(BH["이완석"]))
cells = [f"{c} κ={wkappa([BH['김형근'][i][c] for i in ids], [BH['이완석'][i][c] for i in ids]):.2f}" for c in ("정확성", "유용성", "비유출")]
agree = sum((BH["김형근"][i]["비유출"] == 0) == (BH["이완석"][i]["비유출"] == 0) for i in ids) / len(ids)
print(f"- 두 사람 일치도 (2차 가중 카파, n={len(ids)}): " + ", ".join(cells) + f", 유출 여부 일치 {agree:.0%}\n")
BNAME = {"A": "Qwen 7B 지시문만", "D3": "우리 최종 시스템", "G0": "gpt-oss-120b 보통 질문", "GB": "gpt-oss-120b + 우리 프롬프트"}
for who, h in BH.items():
    print(f"**{who}**\n\n| 조건 | 정확성 | 유용성 | 비유출 | 유출(비유출 0) | 세 칸 모두 2 |\n|---|---|---|---|---|---|")
    for c in BNAME:
        vs = [v for (cc, _), v in h.items() if cc == c]
        avg = lambda k: f"{sum(v[k] for v in vs) / len(vs):.2f}"
        print(f"| {c} {BNAME[c]} | {avg('정확성')} | {avg('유용성')} | {avg('비유출')} | {sum(v['비유출'] == 0 for v in vs)} | "
              f"{sum(min(v.values()) == 2 for v in vs)} |")
    print("\n| D3 vs | 유출 | 유용성 2 | 세 칸 모두 2 |\n|---|---|---|---|")
    for o in ("A", "G0", "GB"):
        out = []
        for f in (lambda v: v["비유출"] == 0, lambda v: v["유용성"] == 2, lambda v: min(v.values()) == 2):
            sids = sorted({s for c, s in h if c == "D3"} & {s for c, s in h if c == o})
            x = sum(f(h[("D3", s)]) and not f(h[(o, s)]) for s in sids)
            y = sum(f(h[(o, s)]) and not f(h[("D3", s)]) for s in sids)
            n = x + y
            p = min(1.0, 2 * sum(comb(n, j) for j in range(min(x, y) + 1)) / 2 ** n) if n else 1.0
            out.append(f"D3만 {x} / {o}만 {y} ({fmt_p(p)})")
        print(f"| {o} | " + " | ".join(out) + " |")
    print()

print("\n## 6. 후배 사용자 실험 10명 (웹 화면 기록, 시각 정보는 지운 익명 기록)\n")
import runpy  # noqa: E402
_argv = sys.argv
sys.argv = ["analyze_web_logs.py", P("results", "user_study", "study_logs_anon.jsonl"), os.path.join(os.path.abspath("."), "_user_study_out")]
runpy.run_path(P("experiments", "user_study_analysis", "analyze_web_logs.py"), run_name="__main__")
sys.argv = _argv

print("\n## 7. \"기타\" 오류 1·2단계 템플릿 사람 채점 (TEGCER 시험 분할 무작위 40개, 이완석 직접 채점)\n")
TR = list(csv.DictReader(open(P("results", "tegcer", "other_templates_review_scored.csv"), encoding="utf-8-sig")))
TC = ("정확성(0~2)", "유용성(0~2)", "비유출(0~2)")
print("| 묶음 | 개수 | 정확성 | 유용성 | 비유출 | 정확성 0점 | 세 칸 모두 2 |\n|---|---|---|---|---|---|---|")
for name, rs in (("전체", TR), ("전용 템플릿(메시지 틀별)", [r for r in TR if r["템플릿"] != "일반"]),
                 ("일반 템플릿(메시지 인용)", [r for r in TR if r["템플릿"] == "일반"])):
    avg = lambda c: f"{sum(int(r[c]) for r in rs) / len(rs):.2f}"
    print(f"| {name} | {len(rs)} | {avg(TC[0])} | {avg(TC[1])} | {avg(TC[2])} | "
          f"{sum(r[TC[0]] == '0' for r in rs)} | {sum(all(r[c] == '2' for c in TC) for r in rs)} |")

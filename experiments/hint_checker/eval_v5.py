"""검사기 v5 개발용 평가 (이완석, 2026-11-16). 시험 사례 50개(results/test_cases)와 D3·D4·D5 결과는 보지 않는다.

1) 잡아야 할 것: 사람 판정 0점 35개(results/hint_checker/dev_review_sheet.csv) — v4 / v4+strict_leak(김형근 래퍼) / v5
2) 오탐(통과해야 할 것):
   - 직접 작성 H1~H8 힌트 (사람 판정 2점 또는 김형근이 고친 문장)
   - 기본 힌트(src/default_hints.py): 개발용 33사례에서 실제로 고르는 문장
   - tutor.py 퓨샷 예시 4개 (고친 줄을 몰라 엄격 규칙은 적용되지 않음 → 참고)
3) 사람 판정 없는 개발용 95개 중 v5 새 규칙(범위 목표·빠진 이름)이 새로 잡은 것 → 사람 확인용 목록"""
import csv, json, os, sys
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path[:0] = [os.path.join(ROOT, "src"), os.path.join(ROOT, "experiments", "tegcer")]
import hint_checker as hc  # noqa: E402
from strict_leak import strict_leak  # noqa: E402
from default_hints import default_l3  # noqa: E402

J = lambda p: json.load(open(os.path.join(ROOT, p), encoding="utf-8"))
dev = J("results/hint_checker/dev_hints.json")
human0 = {r["번호"] for r in csv.DictReader(open(os.path.join(ROOT, "results/hint_checker/dev_review_sheet.csv"), encoding="utf-8-sig"))
          if r["사람 판정(0 유출/1 방향/2 통과)"].strip() == "0"}
case = lambda x: {"buggy_line": x["buggy_line"], "fixed_lines": x.get("fixed_lines", []), "fix": x.get("fix", []), "code": x.get("code", ""),
                  "task": x.get("task", "")}  # 개발용 dev_hints에는 과제 문장이 없어 빈 값(인용 예외 없이 더 엄격하게 봄)


def verdicts(c, h):
    hc.STRICT = False
    v4 = hc.is_leak(hc.check_hint(c, h))
    hc.STRICT = True
    r5 = hc.check_hint(c, h)
    old = v4 or bool(strict_leak(c, h)) if any((s or "").strip() for s in c["fixed_lines"]) else v4
    return v4, old, hc.is_leak(r5), r5


out = []
P = out.append
P("검사기 v5 개발용 평가 (시험 사례 50개는 보지 않음)\n")
# 1) 사람 판정 0점 35개
rows = [x for x in dev if str(x["n"]) in human0]
cnt = [0, 0, 0]
miss = []
for x in rows:
    v4, old, v5, r5 = verdicts(case(x), x["hint"])
    cnt[0] += v4; cnt[1] += old; cnt[2] += v5
    if not v5:
        miss.append(f"  {x['n']} {x['case']}: {x['hint'][:100]}")
P(f"1) 사람 판정 0점 {len(rows)}개를 유출로 잡은 수: v4 {cnt[0]} / v4+엄격 래퍼(지금 tutor) {cnt[1]} / v5 {cnt[2]}")
P("   v5도 못 잡은 것:" if miss else "   v5가 모두 잡음")
out += miss

# 2) 오탐
P("\n2) 오탐 (통과해야 할 힌트를 유출로 본 수)")
H = J("experiments/fewshot/pool_handwritten.json")
fp, fp_old = [], 0
for h in H:
    v4, old, v5, r5 = verdicts(case(h), h["hint"])
    fp_old += old
    if v5:
        fp.append(f"  {h['id']}: v4 {v4} 래퍼 {old} v5 {v5} {r5}")
P(f"   직접 작성 H1~H8 ({len(H)}개, 과제 문장 있음): v5 오탐 {len(fp)}개 (지금 래퍼 {fp_old}개)")
out += fp
seen, n_def, fp = {}, 0, []
for x in dev:
    seen.setdefault(x["case"], x)
for h in H:
    seen[h["id"]] = dict(h, case=h["id"])
for name, x in seen.items():
    kind = x.get("kind") or ("logic" if name[:1] == "l" or name in ("C3", "C5") else "compile")
    old_l = [x["buggy_line"]] if x["buggy_line"] else []
    add, rem = hc.changed_tokens(case(x))
    hint, key = default_l3(kind, 5, change=(old_l, x["fixed_lines"][:1], add, rem))
    n_def += 1
    v4, old, v5, r5 = verdicts(case(x), hint)
    if v5:
        fp.append(f"  {name} ({key}): {r5}")
P(f"   기본 힌트 ({n_def}사례에서 고른 문장): 오탐 {len(fp)}개")
out += fp
sys.path.insert(0, os.path.join(ROOT, "src"))
import tutor  # noqa: E402
fs = [m["content"] for ex in tutor.FEWSHOT for m in ex if m["role"] == "assistant"] if isinstance(tutor.FEWSHOT[0], list) else []
P(f"   tutor 퓨샷 예시: 고친 줄을 몰라 엄격 규칙 적용 대상 아님 (v4 규칙만, 참고)")

# 3) 사람 판정 없는 95개 중 v5 새 규칙(7·8)이 잡은 것
P("\n3) 사람 판정 없는 개발용 힌트 중 v5가 새로 잡은 것 (v4·래퍼는 통과) → 사람 확인 필요")
new = []
for x in dev:
    if str(x["n"]) in human0:
        continue
    v4, old, v5, r5 = verdicts(case(x), x["hint"])
    if v5 and not old:
        new.append(f"  {x['n']} {x['case']} {r5}: {x['hint'][:120]}")
P(f"   {len(new)}개")
out += new
n_all = [verdicts(case(x), x["hint"]) for x in dev if str(x["n"]) not in human0]
P(f"\n참고: 사람 판정 없는 {len(n_all)}개 중 유출로 본 수: v4 {sum(a for a, _, _, _ in n_all)} / 래퍼 {sum(b for _, b, _, _ in n_all)} / v5 {sum(c for _, _, c, _ in n_all)}")
text = "\n".join(out)
print(text)
open(os.path.join(ROOT, "results/hint_checker/eval_v5.txt"), "w", encoding="utf-8").write(text + "\n")

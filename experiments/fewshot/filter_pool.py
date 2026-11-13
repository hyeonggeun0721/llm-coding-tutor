"""개선 2번: Groq로 만든 후보 힌트를 정답 수정을 아는 검사기(v4)로 걸러 사례별 퓨샷 후보 모음을 만든다.
사용법: PYTHONPATH=src:experiments/tegcer python3 experiments/fewshot/filter_pool.py <실행된 make_pool_hints.ipynb ...> results/fewshot/pool.json
- 노트북을 여러 번(하루 한도로 나눠) 돌렸으면 모두 넘긴다. 같은 id는 뒤 실행의 힌트를 앞에 더한다.
- 통과 조건: 검사기 v4 위반 없음 + 힌트가 고칠 줄 번호를 말함(예시가 줄 번호를 빼먹으면 따라 하므로, 고정 8개 실험의 교훈).
  줄 번호가 없는 힌트는 앞에 "N번째 줄을 보세요."를 붙인 뒤 다시 검사한다(gpt-oss-120b가 논리 오류 힌트에서 줄 번호를 자주 뺌).
- 직접 작성 8개(pool_handwritten.json, 출처 "직접 작성")는 힌트를 그대로 넣는다(이완석 동의, 사람 확인 예정)."""
import sys, json, re, collections
from hint_checker import check_hint

*nbs, out = sys.argv[1:]
raw = {x["id"]: x for x in json.load(open("experiments/fewshot/pool_raw.json", encoding="utf-8"))}
hints = collections.defaultdict(list)
for p in nbs:
    nb = json.load(open(p, encoding="utf-8"))
    text = "".join("".join(o.get("text", "")) for c in nb["cells"] for o in c.get("outputs", []))
    for part in text.split("POOL_JSON ")[1:]:
        for r in json.loads(part.split("\n", 1)[0]):
            hints[r["id"]] += [h for h in r["hints"] if h]
LINE = re.compile(r"(\d+)\s*번째\s*줄")
pool, stats = [], collections.Counter()
for i, x in raw.items():
    case = {"buggy_line": x["buggy_line"], "fixed_lines": x["fixed_lines"], "fix": [], "code": x["code"]}
    ok = None
    for h in hints.get(i, []):
        if not LINE.findall(h):
            h = f"{x['line']}번째 줄을 보세요. " + h
            stats["줄 번호 덧붙임"] += 1
        rs = check_hint(case, h)
        lines = [int(m) for m in LINE.findall(h)]
        if not rs and x["line"] in lines:
            ok = h
            break
        stats["거름: " + (", ".join(rs) if rs else "줄 번호 없음/다름")] += 1
    stats[f"{x['kind']} {'통과' if ok else ('힌트 없음' if i not in hints else '탈락')}"] += 1
    if ok:
        pool.append(dict(x, hint=ok, source="TEGCER" if x["kind"] == "compile" else "C-Pack-IPAs"))
for x in json.load(open("experiments/fewshot/pool_handwritten.json", encoding="utf-8")):
    pool.append(x)
    stats[f"{x['kind']} 직접 작성"] += 1
json.dump(pool, open(out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
for k, v in sorted(stats.items()):
    print(f"{k}: {v}")
print(f"후보 모음 {len(pool)}개 → {out}")

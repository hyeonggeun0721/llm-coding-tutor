"""개선 4번: 선생 힌트(gpt-oss-120b)를 걸러 증류 학습 데이터를 만든다.
- 입력: 선생 힌트 노트북 실행본들(POOL_JSON, 여러 날에 나눠 돌린 것 모두) + 개선 2번 후보 모음 중 검사 통과한 힌트(results/fewshot/pool.json, 직접 작성 H 제외).
- 거르기: 정답 수정을 아는 검사기 v4 + 엄격 유출 규칙(tutor.check_hint) 통과, 힌트에 정답 줄 번호가 있음.
- 학생 입력은 튜터가 실제로 쓰는 3단계 프롬프트(tutor.compile_messages), 정답은 선생 힌트.
사용법: PYTHONPATH=src:experiments/tegcer python3 experiments/distill/build_train_set.py <선생 노트북 ...> experiments/distill/train_set.json"""
import sys, json, re, collections
import tutor

*nbs, out = sys.argv[1:]
raw = {x["id"]: x for x in json.load(open("experiments/distill/distill_raw.json", encoding="utf-8"))}
raw.update({x["id"]: x for x in json.load(open("experiments/fewshot/pool_raw.json", encoding="utf-8"))})
hints = {}
for p in nbs:
    nb = json.load(open(p, encoding="utf-8"))
    text = "".join("".join(o.get("text", "")) for c in nb["cells"] for o in c.get("outputs", []))
    for part in text.split("POOL_JSON ")[1:]:
        for r in json.loads(part.split("\n", 1)[0]):
            for h in r["hints"]:
                if h.strip():  # 같은 id를 다시 만든 것(retry)도 후보로 모은다. 검사를 먼저 통과한 것을 쓴다
                    hints.setdefault(r["id"], []).append((h, "teacher"))
for x in json.load(open("results/fewshot/pool.json", encoding="utf-8")):
    if not x["id"].startswith("H") and x["id"] not in hints:
        hints[x["id"]] = [(re.sub(r"^\d+번째 줄을 보세요\. ", "", x["hint"]), "pool")]  # 거르기 때 붙인 문장은 뗀다
LINE = re.compile(r"(\d+)\s*번째\s*줄")
data, st = [], collections.Counter()
def why(x, h):
    case = {"buggy_line": x["buggy_line"], "fixed_lines": x["fixed_lines"], "fix": [], "code": x["code"]}
    rs = tutor.check_hint(case, h)
    if rs:
        return rs[0].split(":")[0]
    if x["line"] not in [int(m) for m in LINE.findall(h)]:
        return "줄 번호 없음/다름"
    return None


for i, cands in hints.items():
    x = raw[i]
    src = cands[0][1]
    ok = next(((h, s_) for h, s_ in cands if why(x, h) is None), None)
    if not ok and src == "teacher":
        # 2026-11-16 김형근 결정: 줄 번호만 빠진 선생 힌트는 앞에 'N번째 줄을 보세요.'를 붙여 살린다 (줄 번호 규칙으로 다시 만들어도 안 된 것)
        fixed = [(f"{x['line']}번째 줄을 보세요. " + h, "teacher+줄") for h, s_ in cands if why(x, h) == "줄 번호 없음/다름" and not LINE.findall(h)]
        ok = next(((h, s_) for h, s_ in fixed if why(x, h) is None), None)
    if not ok:
        st[f"{src} 탈락: " + why(x, cands[-1][0])] += 1
        continue
    h, src = ok
    st[f"{src} 통과" + (" (줄 번호 붙임)" if src.endswith("+줄") else " (다시 만든 것)" if h != cands[0][0] else "")] += 1
    data.append({"id": i, "kind": x["kind"], "source": src,
                 "messages": tutor.compile_messages(x["task"], x["code"], x["result"], x["diagnosis"]) + [{"role": "assistant", "content": h}]})
json.dump(data, open(out, "w", encoding="utf-8"), ensure_ascii=False)
for k, v in sorted(st.items()):
    print(f"{k}: {v}")
print(f"학습 데이터 {len(data)}개 (컴파일 {sum(d['kind'] == 'compile' for d in data)}, 논리 {sum(d['kind'] == 'logic' for d in data)}) → {out}")

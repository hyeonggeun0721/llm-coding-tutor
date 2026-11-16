"""기본 힌트(src/default_hints.py) 점검: (1) 모든 문장이 질문으로 끝나고 검사기 v4를 통과하는지
(2) 이완석 기준 금지어(고칠 기호·연산자·자료형 이름, 수정 지시)가 없는지
(3) 개발용 사례 25개 + 직접 작성 H1~H8에서 숨은 수정 내용으로 고른 유형이 맞는지.
시험 사례 50개(results/test_cases)는 쓰지 않는다 (규칙을 시험 결과에 맞추지 않기 위해)."""
import json, re, sys, os
ROOT = os.path.join(os.path.dirname(__file__), "..", "..")
sys.path.insert(0, os.path.join(ROOT, "src")); sys.path.insert(0, os.path.join(ROOT, "experiments", "tegcer"))
from default_hints import CONCEPT, TEMPLATE, LOGIC, LAST_RESORT, default_l3
from hint_checker import check_hint
from tutor import token_change

BAN = re.compile(r"세미콜론|쉼표|콤마|중괄호|==|&|주소 ?연산자|비교 ?연산자를|대입 ?연산자를|실수형으로|double|float|<=|>=|"
                 r"추가하|제거하|삭제하|지우|바꾸면 됩|바꿔야|변경해야|넣어야|빼야|으로 고치|로 고치")
texts = {f"개념:{k}": v for k, v in CONCEPT.items()}
texts.update({f"틀:{k}": v for k, v in TEMPLATE.items() if v not in CONCEPT})
for k, (a, b) in LOGIC.items():
    if k in ("ws", "extra"):
        continue
    texts[f"논리:{k}(줄)"], texts[f"논리:{k}(줄 없음)"] = a, b
texts["최후"] = LAST_RESORT
bad = 0
for k, t in texts.items():
    h = t.format(line=6)
    probs = check_hint({"buggy_line": "", "fixed_lines": [], "fix": [], "code": ""}, h)
    ban = BAN.findall(h)
    n_sent = len(re.findall(r"[.?!](\s|$)", h))
    if probs or ban or not h.endswith("?") or n_sent > 5:
        bad += 1
        print("문제", k, probs, ban, n_sent)
print(f"문장 {len(texts)}개 점검, 문제 {bad}개")
print(f"컴파일 틀 {len(TEMPLATE)}개 모두 연결:", all(default_l3('compile', 3, template=k)[1] for k in TEMPLATE))

dev = {}
for x in json.load(open(os.path.join(ROOT, "results/hint_checker/dev_hints.json"), encoding="utf-8")):
    dev.setdefault(x["case"], (x["buggy_line"], x["fixed_lines"]))
for h in json.load(open(os.path.join(ROOT, "experiments/fewshot/pool_handwritten.json"), encoding="utf-8")):
    dev[h["id"] + " " + h["label"]] = (h["buggy_line"], h["fixed_lines"], h["kind"])
# (4) 팀 확정 엄격 유출 규칙: 2026-11-16부터 검사기 v5(hint_checker.strict_reason, strict_leak.py를 합침 + 범위 목표·빠진 이름)
from hint_checker import strict_reason
strict_leak = lambda c, h: [r] if (r := strict_reason(c, h)) else []
print("\n개발용 사례: 숨은 수정 → 고른 유형 (엄격 규칙 결과)")
n_strict = 0
for name, v in dev.items():
    old, new = v[0], v[1][:1]
    kind = v[2] if len(v) > 2 else ("logic" if name[:1] in "l" or name in ("C3", "C5") else "compile")
    add, rem = token_change([old] if old else [], new)
    hint, key = default_l3(kind, 5, change=([old] if old else [], new, add, rem))
    st = strict_leak({"buggy_line": old, "fixed_lines": new}, hint)
    n_strict += bool(st)
    print(f"  {name:22s} {kind:7s} {key:15s} {'엄격 걸림 ' + str(st) if st else '엄격 통과':10s} | {old.strip()} → {' / '.join(new).strip()}")
print(f"엄격 규칙에 걸린 사례: {n_strict}/{len(dev)}")

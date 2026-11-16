"""기타 템플릿 평가: 분류기가 기타로 넘긴 시험 제출(근사)에 템플릿을 적용해
(1) 전용 템플릿이 맞는 비율, (2) 템플릿이 가리킨 줄이 학생이 실제 고친 줄인 비율, (3) 검사기의 정답 유출 판정을 본다.
기타 근사는 other_message_stats.py와 같다.
2026-11-16: 엄격 기준(v4 + strict_leak, docs/leak_criteria_draft.md) 판정도 같이 센다. 사용법: python3 other_templates_eval.py <dataset.csv> [예시 출력 수]"""
import sys, os, csv, re, collections, random
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.svm import LinearSVC
from sklearn.model_selection import train_test_split
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, "..", "hint_quality")); sys.path.insert(0, os.path.join(HERE, "..", "..", "src"))
from other_templates import render
from checker_v3 import check_hint, is_leak
import hint_checker as v4
from strict_leak import strict_leak, changed_names, NAMES


def strict_screen(case, hint, msg):
    """엄격 규칙 + 화면 예외(docs/leak_criteria_draft.md 2번): clang 메시지에 따옴표로 나온 기호·키워드는 말해도 통과."""
    shown = set(re.findall(r"'([^']+)'", msg))
    text = re.sub(r"\d+\s*번째\s*줄", "", hint)
    for k in sorted(changed_names([case["buggy_line"]], case["fixed_lines"])):
        if k in shown:
            continue
        for pat in NAMES[k]:
            if re.search(pat, text):
                return [f"엄격 유출(화면 예외 뒤): {k}"]
    return []

csv.field_size_limit(10**9)
rows = list(csv.DictReader(open(sys.argv[1], newline="", encoding="utf-8", errors="replace")))
LINE_RE = re.compile(r"^[^\n:]*:(\d+):\d+: error: (.*)$", re.M)
data = []
for r in rows:
    errs = LINE_RE.findall(r["errorClang"])
    if not errs:
        continue
    ln = int(errs[0][0]); lines = r["sourceText"].split("\n")
    prev = lines[ln - 2] if 0 <= ln - 2 < len(lines) else ""; cur = lines[ln - 1] if 0 <= ln - 1 < len(lines) else ""
    data.append((f"{prev} \n {cur} \n " + " ; ".join(m for _, m in errs[:3]), r))
labels = [r["errSet_diffs"] for _, r in data]
counts = collections.Counter(labels)
named = {k for k, v in counts.items() if v >= 50}
tr, te = train_test_split(np.arange(len(data)), test_size=0.2, random_state=0)
y = np.array([l if l in named else "__OTHER__" for l in labels])
tok = r"[A-Za-z_][A-Za-z_0-9.]*|\d+|==|<=|>=|!=|&&|\|\||\+\+|--|[^\sA-Za-z_0-9]"
vec = TfidfVectorizer(token_pattern=tok, lowercase=False, ngram_range=(1, 3), min_df=2, sublinear_tf=True)
clf = LinearSVC(C=0.5).fit(vec.fit_transform([data[i][0] for i in tr]), y[tr])
dec = clf.decision_function(vec.transform([data[i][0] for i in te]))
pred = clf.classes_[dec.argmax(1)]; score = dec.max(1); specific = pred != "__OTHER__"
need = max(int(round(0.555 * len(te))) - int((~specific).sum()), 0)
cut = np.sort(score[specific])[need - 1] if need else -np.inf
other = te[(~specific) | (score <= cut)]

screen = collections.Counter(); screen_ex = collections.defaultdict(list)
strict = collections.Counter(); strict_ex = collections.defaultdict(list)
by_t = collections.Counter(); same = collections.Counter(); leak = collections.Counter(); fails = collections.Counter()
examples = collections.defaultdict(list)
for i in other:
    r = data[i][1]
    h = render(r["errorClang"])
    t = h["template"]; by_t[t] += 1
    try:
        same[t] += int(r["lineNums_Text"].split()[0].strip(",")) == h["line"]
    except (ValueError, IndexError):
        pass
    case = {"buggy_line": r["sourceLineText"], "fixed_lines": [r["targetLineText"]], "fix": []}
    for lv in ("level1", "level2"):
        rs = check_hint(case, h[lv])
        leak[(t, lv)] += is_leak(rs)
        for x in rs:
            fails[(lv, x)] += 1
        sc = dict(case, code=r["sourceText"])
        rs2 = v4.check_hint(sc, h[lv]) + strict_leak(sc, h[lv])
        if v4.is_leak(rs2) or any("엄격" in x for x in rs2):
            strict[(t, lv)] += 1
            if len(strict_ex[(t, lv)]) < 2:
                strict_ex[(t, lv)].append((r["sourceLineText"].strip()[:50], r["targetLineText"].strip()[:50], rs2))
        msg = LINE_RE.findall(r["errorClang"])[0][1]
        rs3 = [x for x in v4.check_hint(sc, h[lv]) if v4.is_leak([x])] + strict_screen(sc, h[lv], msg)
        if rs3:
            screen[(t, lv)] += 1
            if len(screen_ex[(t, lv)]) < 2:
                screen_ex[(t, lv)].append((r["sourceLineText"].strip()[:50], r["targetLineText"].strip()[:50], msg[:40], rs3))
    if len(examples[t]) < 2:
        examples[t].append((r["sourceLineText"].strip()[:60], r["targetLineText"].strip()[:60], h["level2"]))
n = len(other)
print(f"기타 근사 {n}개 | 전용 템플릿 적용 {1 - by_t['일반'] / n:.1%} | 일반 템플릿 {by_t['일반'] / n:.1%}")
print(f"템플릿이 가리킨 줄 = 학생이 고친 줄: {sum(same.values()) / n:.1%}")
print(f"검사기 정답 유출: 1단계 {sum(v for (t, l), v in leak.items() if l == 'level1')}/{n}, 2단계 {sum(v for (t, l), v in leak.items() if l == 'level2')}/{n}")
print("검사기 사유별 (단계, 사유): " + ", ".join(f"{k}={v}" for k, v in fails.most_common()))
print(f"엄격 기준(v4+엄격 규칙) 유출: 1단계 {sum(v for (t, l), v in strict.items() if l == 'level1')}/{n}, 2단계 {sum(v for (t, l), v in strict.items() if l == 'level2')}/{n}")
print(f"엄격 기준 + 화면 예외(clang 메시지에 나온 기호 통과) 유출: 1단계 {sum(v for (t, l), v in screen.items() if l == 'level1')}/{n}, 2단계 {sum(v for (t, l), v in screen.items() if l == 'level2')}/{n}")
print("\n템플릿 | 기타 근사 중 비율 | 줄 일치 | 2단계 유출(v3) | 엄격 1·2단계 | 엄격+화면 예외 1·2단계")
for t, c in by_t.most_common():
    print(f"  {t} | {c / n:.1%} | {same[t] / c:.0%} | {leak[(t, 'level2')]} | {strict[(t, 'level1')]}·{strict[(t, 'level2')]} | {screen[(t, 'level1')]}·{screen[(t, 'level2')]}")
print("\n엄격+화면 예외 유출 예 (버그 줄 → 고친 줄 | clang 메시지 | 사유)")
for (t, lv), ex in sorted(screen_ex.items()):
    for b, f, m, rs3 in ex:
        print(f"  [{t} {lv}] {b} → {f} | {m} | {', '.join(rs3)}")
print("\n엄격 기준 유출 예 (버그 줄 → 고친 줄 | 사유)")
for (t, lv), ex in sorted(strict_ex.items()):
    for b, f, rs2 in ex:
        print(f"  [{t} {lv}] {b} → {f} | {', '.join(rs2)}")
k = int(sys.argv[2]) if len(sys.argv) > 2 else 0
if k:
    print("\n예시 (버그 줄 → 고친 줄 | 2단계 힌트)")
    for t, ex in list(examples.items())[:k]:
        for b, f, h2 in ex[:1]:
            print(f"  [{t}] {b} → {f} | {h2}")

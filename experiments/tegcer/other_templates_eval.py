"""기타 템플릿 평가: 분류기가 기타로 넘긴 시험 제출(근사)에 템플릿을 적용해
(1) 전용 템플릿이 맞는 비율, (2) 템플릿이 가리킨 줄이 학생이 실제 고친 줄인 비율, (3) 검사기의 정답 유출 판정을 본다.
기타 근사는 other_message_stats.py와 같다. 사용법: python3 other_templates_eval.py <dataset.csv> [예시 출력 수]"""
import sys, os, csv, re, collections, random
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.svm import LinearSVC
from sklearn.model_selection import train_test_split
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, "..", "hint_quality"))
from other_templates import render
from checker_v3 import check_hint, is_leak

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
    if len(examples[t]) < 2:
        examples[t].append((r["sourceLineText"].strip()[:60], r["targetLineText"].strip()[:60], h["level2"]))
n = len(other)
print(f"기타 근사 {n}개 | 전용 템플릿 적용 {1 - by_t['일반'] / n:.1%} | 일반 템플릿 {by_t['일반'] / n:.1%}")
print(f"템플릿이 가리킨 줄 = 학생이 고친 줄: {sum(same.values()) / n:.1%}")
print(f"검사기 정답 유출: 1단계 {sum(v for (t, l), v in leak.items() if l == 'level1')}/{n}, 2단계 {sum(v for (t, l), v in leak.items() if l == 'level2')}/{n}")
print("검사기 사유별 (단계, 사유): " + ", ".join(f"{k}={v}" for k, v in fails.most_common()))
print("\n템플릿 | 기타 근사 중 비율 | 줄 일치 | 2단계 유출")
for t, c in by_t.most_common():
    print(f"  {t} | {c / n:.1%} | {same[t] / c:.0%} | {leak[(t, 'level2')]}")
k = int(sys.argv[2]) if len(sys.argv) > 2 else 0
if k:
    print("\n예시 (버그 줄 → 고친 줄 | 2단계 힌트)")
    for t, ex in list(examples.items())[:k]:
        for b, f, h2 in ex[:1]:
            print(f"  [{t}] {b} → {f} | {h2}")

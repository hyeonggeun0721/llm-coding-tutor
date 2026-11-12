"""기준선(TF-IDF + 선형 SVM, K=56)에 '확신 낮으면 기타' 처리를 했을 때의 맞는/틀린 구체적 진단 곡선.
UniXcoder 결과와 같은 틀린 진단 비율에서 비교하기 위해 쓴다. 사용법: python3 baseline_threshold.py <dataset.csv>"""
import sys, csv, re, collections
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.svm import LinearSVC
from sklearn.model_selection import train_test_split

csv.field_size_limit(10**9)
rows = list(csv.DictReader(open(sys.argv[1], newline="", encoding="utf-8", errors="replace")))
LINE_RE = re.compile(r"^[^\n:]*:(\d+):\d+: error: (.*)$", re.M)
texts, labels = [], []
for r in rows:
    m = LINE_RE.search(r["errorClang"])
    if not m:
        continue
    ln = int(m.group(1)); lines = r["sourceText"].split("\n")
    prev = lines[ln - 2] if 0 <= ln - 2 < len(lines) else ""
    cur = lines[ln - 1] if 0 <= ln - 1 < len(lines) else ""
    texts.append(f"{prev} \n {cur} \n " + " ; ".join(x[1] for x in LINE_RE.findall(r["errorClang"])[:3]))
    labels.append(r["errSet_diffs"])
counts = collections.Counter(labels)
tr, te = train_test_split(np.arange(len(labels)), test_size=0.2, random_state=0)
named = {k for k, v in counts.items() if v >= 50}
y = np.array([l if l in named else "__OTHER__" for l in labels])
tok = r"[A-Za-z_][A-Za-z_0-9.]*|\d+|==|<=|>=|!=|&&|\|\||\+\+|--|[^\sA-Za-z_0-9]"
vec = TfidfVectorizer(token_pattern=tok, lowercase=False, ngram_range=(1, 3), min_df=2, sublinear_tf=True)
Xtr = vec.fit_transform([texts[i] for i in tr]); Xte = vec.transform([texts[i] for i in te])
clf = LinearSVC(C=0.5).fit(Xtr, y[tr])
dec = clf.decision_function(Xte); pred = clf.classes_[dec.argmax(1)]; score = dec.max(1)
yt = y[te]; named_mask = yt != "__OTHER__"
print("K =", len(named))
print("SVM 점수 기준 | 맞는 구체적 진단 | 틀린 구체적 진단")
for q in (0, 10, 20, 30, 40, 50):
    t = np.percentile(score, q) if q else -np.inf
    p = np.where(score >= t, pred, "__OTHER__")
    print(f"하위 {q:2d}% 기타 처리 | {((p == yt) & named_mask).mean():.1%} | {((p != yt) & (p != '__OTHER__')).mean():.1%}")

"""TEGCER 오류-수정 유형 분류 기준선: 유형 개수(K)에 따라 정확도와 적용 범위가 어떻게 바뀌는지 본다."""
import sys, csv, re, collections
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.svm import LinearSVC
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score, f1_score

csv.field_size_limit(10**9)
rows = list(csv.DictReader(open(sys.argv[1], newline="", encoding="utf-8", errors="replace")))
print("rows", len(rows))

LINE_RE = re.compile(r"^[^\n:]*:(\d+):\d+: error: (.*)$", re.M)

def clang_view(r):
    """실제 사용 상황: 컴파일러가 가리킨 줄과 바로 윗줄, 그리고 오류 메시지만 본다."""
    m = LINE_RE.search(r["errorClang"])
    if not m:
        return None
    ln = int(m.group(1))
    lines = r["sourceText"].split("\n")
    prev = lines[ln - 2] if 0 <= ln - 2 < len(lines) else ""
    cur = lines[ln - 1] if 0 <= ln - 1 < len(lines) else ""
    msgs = " ; ".join(x[1] for x in LINE_RE.findall(r["errorClang"])[:3])
    return f"{prev} \n {cur} \n {msgs}", ln

same = tot = 0
feats_real, feats_oracle, labels = [], [], []
for r in rows:
    v = clang_view(r)
    if v is None:
        continue
    tot += 1
    try:
        if int(r["lineNums_Text"]) == v[1]:
            same += 1
    except ValueError:
        pass
    feats_real.append(v[0])
    feats_oracle.append(r["sourceLineAbs"] + " \n " + r["ErrSet"])
    labels.append(r["errSet_diffs"])
print(f"usable rows {tot}; clang's first error line is the line the student actually fixed: {same / tot:.1%}")

counts = collections.Counter(labels)
idx = np.arange(len(labels))
tr, te = train_test_split(idx, test_size=0.2, random_state=0)
tok = r"[A-Za-z_][A-Za-z_0-9.]*|\d+|==|<=|>=|!=|&&|\|\||\+\+|--|[^\sA-Za-z_0-9]"

def run(feats, min_count):
    named = {k for k, v in counts.items() if v >= min_count}
    y = np.array([l if l in named else "__OTHER__" for l in labels])
    vec = TfidfVectorizer(token_pattern=tok, lowercase=False, ngram_range=(1, 3), min_df=2, sublinear_tf=True)
    Xtr = vec.fit_transform([feats[i] for i in tr]); Xte = vec.transform([feats[i] for i in te])
    clf = LinearSVC(C=0.5).fit(Xtr, y[tr])
    p = clf.predict(Xte); yt = y[te]
    in_named = yt != "__OTHER__"
    return dict(
        K=len(named),
        coverage=in_named.mean(),
        acc=accuracy_score(yt, p),
        macro_f1=f1_score(yt, p, average="macro", zero_division=0),
        acc_named=(p[in_named] == yt[in_named]).mean(),
        useful=((p == yt) & in_named).mean(),            # 전체 제출 중 '구체적 유형을 맞게 진단'한 비율
        wrong_specific=((p != yt) & (p != "__OTHER__")).mean(),  # 전체 중 '틀린 구체적 유형'을 낸 비율
    )

for name, feats in (("oracle line (논문과 같은 입력: 학생이 고친 줄)", feats_oracle), ("realistic (컴파일러가 가리킨 줄 + 윗줄 + 메시지)", feats_real)):
    print("\n##", name)
    print(f"{'min':>4} {'K':>4} {'coverage':>9} {'acc':>6} {'macroF1':>8} {'acc|named':>10} {'useful':>7} {'wrongSpecific':>14}")
    for mc in (200, 100, 50, 30, 10):
        r = run(feats, mc)
        print(f"{mc:>4} {r['K']:>4} {r['coverage']:>9.1%} {r['acc']:>6.1%} {r['macro_f1']:>8.2f} {r['acc_named']:>10.1%} {r['useful']:>7.1%} {r['wrong_specific']:>14.1%}")

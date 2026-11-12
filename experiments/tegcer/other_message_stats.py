"""분류기가 "기타"로 넘긴 컴파일 오류 제출을 컴파일러 메시지 틀로 묶어, 1·2단계 템플릿을 몇 개 쓰면 얼마나 덮는지 본다.
- 메시지 틀: 첫 오류 메시지에서 학생이 지은 이름·타입·숫자를 지운 것. 기호와 제어 키워드는 남긴다
  (예: expected ';' after expression, use of undeclared identifier 'X').
- "기타" 근사: 시험 분할(분류기와 같은 80/20, random_state=0)에서 TF-IDF+SVM 기준선이 기타로 예측했거나
  결정 점수가 낮은 제출을, UniXcoder 실험과 같은 비율(55.5%)만큼 고른 것. 실제 유형이 56개 밖인 제출도 따로 본다.
- 틀의 순위는 학습 분할에서 실제 유형이 56개 밖인 제출의 빈도로 정한다(시험 분할을 보지 않음).
- 틀마다: 고칠 때 가장 흔히 넣거나 뺀 토큰의 비율(순도), 컴파일러가 가리킨 줄 = 학생이 실제 고친 줄 비율.
사용법: python3 other_message_stats.py <dataset.csv> [출력 json]"""
import sys, csv, re, json, collections
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.svm import LinearSVC
from sklearn.model_selection import train_test_split

csv.field_size_limit(10**9)
rows = list(csv.DictReader(open(sys.argv[1], newline="", encoding="utf-8", errors="replace")))
LINE_RE = re.compile(r"^[^\n:]*:(\d+):\d+: error: (.*)$", re.M)
KEEP = {"if", "else", "for", "while", "do", "switch", "case", "return", "break", "continue", "struct", "main"}


def quoted(m):
    q = m.group(1)
    return f"'{q}'" if (q in KEEP or re.fullmatch(r"[^\w\s]{1,3}", q)) else "'X'"


def template(msg):
    msg = re.sub(r"'([^']*)'", quoted, msg)
    msg = re.sub(r"\(aka [^)]*\)", "", msg)
    return re.sub(r"\d+", "N", msg).strip()


data = []
for r in rows:
    errs = LINE_RE.findall(r["errorClang"])
    if not errs:
        continue
    ln = int(errs[0][0])
    lines = r["sourceText"].split("\n")
    prev = lines[ln - 2] if 0 <= ln - 2 < len(lines) else ""
    cur = lines[ln - 1] if 0 <= ln - 1 < len(lines) else ""
    msgs = " ; ".join(m for _, m in errs[:3])
    try:
        fixed_line = int(r["lineNums_Text"].split()[0].strip(","))
    except (ValueError, IndexError):
        fixed_line = None
    edits = [t.strip() for t in (r["diffAbs_ins"] + "\n" + r["diffAbs_del"]).split("\n") if t.strip()]
    data.append(dict(feat=f"{prev} \n {cur} \n {msgs}", label=r["errSet_diffs"], tmpl=template(errs[0][1]),
                     same_line=fixed_line == ln, edit=edits[0] if edits else "", msg=errs[0][1], line=cur.strip()))

labels = [d["label"] for d in data]
counts = collections.Counter(labels)
named = {k for k, v in counts.items() if v >= 50}
idx = np.arange(len(data))
tr, te = train_test_split(idx, test_size=0.2, random_state=0)
y = np.array([l if l in named else "__OTHER__" for l in labels])
tok = r"[A-Za-z_][A-Za-z_0-9.]*|\d+|==|<=|>=|!=|&&|\|\||\+\+|--|[^\sA-Za-z_0-9]"
vec = TfidfVectorizer(token_pattern=tok, lowercase=False, ngram_range=(1, 3), min_df=2, sublinear_tf=True)
Xtr = vec.fit_transform([data[i]["feat"] for i in tr]); Xte = vec.transform([data[i]["feat"] for i in te])
clf = LinearSVC(C=0.5).fit(Xtr, y[tr])
dec = clf.decision_function(Xte)
pred = clf.classes_[dec.argmax(1)]
score = dec.max(1)
specific = pred != "__OTHER__"
need = max(int(round(0.555 * len(te))) - int((~specific).sum()), 0)
cut = np.sort(score[specific])[need - 1] if need else -np.inf
other = (~specific) | (score <= cut)
tail = y[te] == "__OTHER__"
g_other, g_tail = te[other], te[tail]
print(f"시험 {len(te)}개 | 기타 근사 {other.sum()}개 ({other.mean():.1%}) | 실제 유형이 56개 밖 {tail.sum()}개 ({tail.mean():.1%})")

tr_tail = collections.Counter(data[i]["tmpl"] for i in tr if y[i] == "__OTHER__")
tr_all = collections.defaultdict(list)
for i in tr:
    tr_all[data[i]["tmpl"]].append(i)
ranked = [t for t, _ in tr_tail.most_common()]
print(f"서로 다른 메시지 틀: 학습 분할 {len(tr_all)}개")
print("상위 틀 수 | 기타 근사 덮음 | 56개 밖 유형 덮음 | 시험 전체 덮음")
for k in (5, 10, 15, 20, 25, 30, 40):
    top = set(ranked[:k])
    cov = lambda g: np.mean([data[i]["tmpl"] in top for i in g])
    print(f"COV {k} | {cov(g_other):.1%} | {cov(g_tail):.1%} | {cov(te):.1%}")

other_by_t = collections.defaultdict(list)
for i in g_other:
    other_by_t[data[i]["tmpl"]].append(i)
print("\n순위 | 틀 | 학습(전체/56개 밖) | 기타 근사 중 비율 | 가장 흔한 수정(비율) | 컴파일러 줄 = 고친 줄 (기타 근사)")
out = []
for rank, t in enumerate(ranked[:30], 1):
    L = tr_all[t]
    ec = collections.Counter(data[i]["edit"] for i in L)
    e, c = ec.most_common(1)[0]
    G = other_by_t.get(t, [])
    same = float(np.mean([data[i]["same_line"] for i in G])) if G else float("nan")
    out.append(dict(rank=rank, template=t, n_train=len(L), n_train_tail=tr_tail[t], other_share=len(G) / len(g_other),
                    top_edits=ec.most_common(5), same_line_other=same,
                    examples=[(data[i]["msg"], data[i]["line"]) for i in L[:4]]))
    print(f"T{rank} | {t} | {len(L)}/{tr_tail[t]} | {len(G) / len(g_other):.1%} | {e} ({c / len(L):.0%}) | {same:.0%}")
same_all = np.mean([data[i]["same_line"] for i in g_other])
print(f"\n기타 근사 전체에서 컴파일러 줄 = 고친 줄: {same_all:.1%}")
if len(sys.argv) > 2:
    json.dump(out, open(sys.argv[2], "w", encoding="utf-8"), ensure_ascii=False, indent=1)

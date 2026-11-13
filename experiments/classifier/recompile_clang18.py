"""개선 3번 데이터 준비: TEGCER 전체 프로그램을 지금 쓰는 clang 18로 다시 컴파일해 오류 메시지를 새로 모은다.
분류기는 2015년 무렵 clang 메시지로 학습했고 실행 때는 clang 18 메시지가 들어오므로(첫 메시지 틀 일치 88.8%), 학습 입력을 실행 때와 맞춘다.
사용법: python3 recompile_clang18.py <dataset.csv> <출력 jsonl> [작업 수]
출력 한 줄: {"i": 행 번호, "stderr": clang 18 오류 출력(error 줄만, 최대 3개 + 첫 줄 번호)}"""
import sys, csv, json, os, re, subprocess, tempfile
from concurrent.futures import ThreadPoolExecutor

csv.field_size_limit(10**9)
rows = list(csv.DictReader(open(sys.argv[1], newline="", encoding="utf-8", errors="replace")))
out_path, jobs = sys.argv[2], int(sys.argv[3]) if len(sys.argv) > 3 else os.cpu_count()
done = set()
if os.path.exists(out_path):
    done = {json.loads(l)["i"] for l in open(out_path, encoding="utf-8")}
ERR = re.compile(r"^[^\n:]*:\d+:\d+: error: .*$", re.M)
tmp = tempfile.mkdtemp()


def run(i):
    p = os.path.join(tmp, f"p{i}.c")
    open(p, "w", encoding="utf-8").write(rows[i]["sourceText"])
    try:
        err = subprocess.run(["clang-18", "-fsyntax-only", "-w", "-fno-color-diagnostics", "-ferror-limit=5", p],
                             capture_output=True, text=True, timeout=20).stderr
    except subprocess.TimeoutExpired:
        err = "TIMEOUT"
    os.remove(p)
    return {"i": i, "stderr": "\n".join(ERR.findall(err)[:3]).replace(p, "prog.c")}


with open(out_path, "a", encoding="utf-8") as f, ThreadPoolExecutor(jobs) as ex:
    for n, r in enumerate(ex.map(run, [i for i in range(len(rows)) if i not in done])):
        f.write(json.dumps(r, ensure_ascii=False) + "\n")
        if n % 2000 == 0:
            print(n, flush=True)
print("DONE", len(rows))

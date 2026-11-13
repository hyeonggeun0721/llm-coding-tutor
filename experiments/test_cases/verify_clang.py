# 시험 사례 50개를 clang으로도 확인한다. (작성: 이완석, 2026-11-13)
#
# 배경: 2026-11-12 팀 결정으로 튜터의 컴파일러가 gcc에서 clang으로 바뀌었다(src/tutor.py는 `clang -w`).
#       test_cases_v1.json의 result·kind는 gcc 13 기준이라, 튜터가 보는 결과와 다를 수 있다.
#       v1 파일은 이미 자동 평가(experiments/eval/)에 쓰였으므로 고치지 않고, clang 결과를 별도 파일로 남긴다.
#
# 사용: python3 experiments/test_cases/verify_clang.py
# 출력: results/test_cases/clang_check.json  (사례별 clang 결과 문장, 튜터 기준 분류)
#       results/test_cases/clang_check.txt   (요약과 gcc와 달라진 사례)
#
# 확인하는 것
#   1) 버그판: 튜터와 같은 `clang -w`로 컴파일·실행했을 때 실패하는가 (컴파일 실패, 또는 기대 출력과 다름)
#   2) 수정판: clang -Wall -Wextra에서 경고 없이 컴파일되고 기대 출력을 내는가
#   3) 학생이 보는 메시지(clang -Wall -Wextra의 error/warning 줄)와, gcc 기준 kind와 달라진 점
import json, os, re, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, HERE)
from cases_def import CASES  # noqa: E402
from build_test_cases import apply_fixes, show, TIMEOUT  # noqa: E402

DIAG = re.compile(r"\b(error|warning):|undefined reference")


def run(cmd_flags, code, stdin, wd, fname):
    src, exe = os.path.join(wd, fname), os.path.join(wd, fname[:-2])
    open(src, "w", encoding="utf-8").write(code + "\n")
    cp = subprocess.run(["clang"] + cmd_flags + [src, "-o", exe, "-lm"], capture_output=True, text=True)
    diags = [re.sub(r"^.*?/(%s)" % re.escape(fname), r"\1", l).strip()
             for l in cp.stderr.splitlines() if DIAG.search(l)]
    diags = [re.sub(r"^/usr/bin/ld: [^:]*: ", "", d) for d in diags]
    if cp.returncode != 0:
        return dict(compiled=False, diags=diags)
    try:
        rp = subprocess.run([exe], input=stdin, capture_output=True, text=True, timeout=TIMEOUT)
        return dict(compiled=True, diags=diags, stdout=rp.stdout, returncode=rp.returncode, timeout=False)
    except subprocess.TimeoutExpired as e:
        out = e.stdout.decode() if isinstance(e.stdout, bytes) else (e.stdout or "")
        return dict(compiled=True, diags=diags, stdout=out, returncode=None, timeout=True)


def tutor_kind(r, expected):
    """튜터(clang -w) 기준 분류: compile_error / link_error / wrong_output / timeout / crash / pass"""
    if not r["compiled"]:
        return "link_error" if any("undefined reference" in d or "linker command failed" in d for d in r["diags"]) else "compile_error"
    if r["timeout"]:
        return "timeout"
    if r["returncode"] and r["returncode"] < 0:
        return "crash"
    return "pass" if r["stdout"].rstrip("\n") == expected.rstrip("\n") else "wrong_output"


def main():
    ver = subprocess.run(["clang", "--version"], capture_output=True, text=True).stdout.splitlines()[0]
    rows, problems = [], []
    with tempfile.TemporaryDirectory() as wd:
        for c in CASES:
            fname = f"{c['id'].lower()}.c"
            fixed = apply_fixes(c["code"], c["fixes"])
            tut = run(["-w"], c["code"], c["stdin"], wd, fname)             # 튜터와 같은 옵션
            msg = run(["-Wall", "-Wextra"], c["code"], c["stdin"], wd, fname)  # 학생에게 보일 메시지
            fx = run(["-Wall", "-Wextra"], fixed, c["stdin"], wd, fname)
            k = tutor_kind(tut, c["expected"])
            fixed_ok = fx["compiled"] and not fx["diags"] and not fx["timeout"] and fx["returncode"] == 0 and fx["stdout"] == c["expected"]
            first_err = next((d for d in msg["diags"] if "error:" in d or "undefined reference" in d), None)
            m = re.match(r"[^:]+:(\d+):", first_err or "")
            row = dict(id=c["id"], gcc_kind=c["kind"], tutor_kind=k, clang_warnings=[d for d in msg["diags"] if "warning:" in d][:3],
                       clang_first_error=first_err, clang_error_line=int(m.group(1)) if m else None, line_no=c["line_no"],
                       actual_output=tut.get("stdout"), fixed_ok=fixed_ok)
            rows.append(row)
            if k == "pass":
                problems.append(f"{c['id']}: 튜터(clang -w) 기준으로 버그가 드러나지 않음 (출력 {show(tut['stdout'])})")
            if not fixed_ok:
                problems.append(f"{c['id']}: 수정판이 clang에서 경고 없이 기대 출력을 내지 못함 {fx['diags'][:2]}")
    os.makedirs(os.path.join(ROOT, "results", "test_cases"), exist_ok=True)
    json.dump(dict(clang=ver, tutor_flags="-w", message_flags="-Wall -Wextra", cases=rows),
              open(os.path.join(ROOT, "results", "test_cases", "clang_check.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)

    from collections import Counter
    cnt = Counter((r["gcc_kind"], r["tutor_kind"]) for r in rows)
    out = [f"clang: {ver} / 튜터 옵션 -w, 메시지 옵션 -Wall -Wextra / 실행 제한 {TIMEOUT}초", "",
           "gcc 기준 kind → 튜터(clang -w) 기준 결과 (사례 수)"]
    out += [f"  {g:13s} → {t:12s} {n}" for (g, t), n in sorted(cnt.items())]
    out += ["", f"버그가 드러나지 않거나 수정판이 실패한 사례: {len(problems)}개"] + ["  " + p for p in problems]
    diff_line = [r for r in rows if r["clang_error_line"] and r["clang_error_line"] != r["line_no"]]
    out += ["", f"clang 첫 오류 줄이 고칠 줄(line_no)과 다른 사례: {len(diff_line)}개"]
    out += [f"  {r['id']}: clang {r['clang_error_line']}번째 줄, 고칠 줄 {r['line_no']} | {r['clang_first_error']}" for r in diff_line]
    changed = [r for r in rows if (r["gcc_kind"] in ("compile_error", "link_error")) != (r["tutor_kind"] in ("compile_error", "link_error"))]
    out += ["", f"gcc와 컴파일 성공·실패가 달라진 사례: {len(changed)}개"]
    out += [f"  {r['id']}: gcc {r['gcc_kind']} → clang {r['tutor_kind']} | {r['clang_first_error'] or r['clang_warnings'][:1]}" for r in changed]
    open(os.path.join(ROOT, "results", "test_cases", "clang_check.txt"), "w", encoding="utf-8").write("\n".join(out) + "\n")
    print("\n".join(out))
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())

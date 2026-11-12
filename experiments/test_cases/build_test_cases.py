# 시험 사례 50개를 gcc로 검증하고 JSON으로 내보낸다. (작성: 이완석, 2026-11-12)
#
# 사용: python3 experiments/test_cases/build_test_cases.py
# 출력: results/test_cases/test_cases_v1.json   (힌트 실험 노트북에서 불러 쓰는 사례 파일)
#       results/test_cases/verify_log.txt       (사례별 검증 기록)
#
# 사례마다 확인하는 것
#   1) 버그판: kind에 맞게 실패하는가 (compile_error=컴파일 실패, link_error=링크 실패,
#      warning=경고가 나고 실행됨, logic=경고 없이 실행되지만 기대 출력과 다르거나 끝나지 않음)
#   2) 수정판: fixes를 적용하면 gcc -Wall -Wextra에서 경고 없이 컴파일되고, 기대 출력을 그대로 내는가
#   3) line_no 줄과 fixes의 원래 줄 내용이 코드와 맞는가
# 버그판의 "result"(학생이 보는 컴파일·실행 결과)는 여기서 실제 실행한 값으로 채운다.
import json, os, re, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, HERE)
from cases_def import CASES  # noqa: E402

GCC = ["gcc", "-Wall", "-Wextra"]
TIMEOUT = 2


def apply_fixes(code, fixes):
    lines = code.split("\n")
    for ln, old, _ in fixes:
        assert lines[ln - 1] == old, f"fix 원래 줄 불일치 ({ln}번째 줄): {lines[ln - 1]!r} != {old!r}"
    for ln, _, new in sorted(fixes, key=lambda f: -f[0]):
        if new is None:
            del lines[ln - 1]
        else:
            lines[ln - 1:ln] = new.split("\n")
    return "\n".join(lines)


def diag_lines(stderr, fname):
    """gcc 출력에서 학생이 보는 error/warning 줄만 뽑는다 (note·코드 표시 줄 제외)."""
    out = []
    for line in stderr.splitlines():
        if re.search(r"\b(error|warning):", line) or "undefined reference" in line:
            line = re.sub(r"^.*?/(%s)" % re.escape(fname), r"\1", line)  # 임시 경로 제거
            line = re.sub(r"^/usr/bin/ld: [^:]*: ", "", line)  # 링커 접두어 정리
            out.append(line.strip())
    return out


def build_and_run(code, fname, stdin, workdir):
    src = os.path.join(workdir, fname)
    exe = os.path.join(workdir, fname[:-2])
    with open(src, "w", encoding="utf-8") as f:
        f.write(code + "\n")
    cp = subprocess.run(GCC + [src, "-o", exe], capture_output=True, text=True)
    diags = diag_lines(cp.stderr, fname)
    if cp.returncode != 0:
        return dict(compiled=False, diags=diags, raw=cp.stderr)
    try:
        rp = subprocess.run([exe], input=stdin, capture_output=True, text=True, timeout=TIMEOUT)
        run = dict(stdout=rp.stdout, returncode=rp.returncode, timeout=False)
    except subprocess.TimeoutExpired as e:
        out = e.stdout.decode() if isinstance(e.stdout, bytes) else (e.stdout or "")
        run = dict(stdout=out, returncode=None, timeout=True)
    return dict(compiled=True, diags=diags, raw=cp.stderr, **run)


def show(s):
    return s.replace("\n", "\\n") if s else "(출력 없음)"


def result_text(r, stdin, expected):
    parts = []
    if not r["compiled"]:
        kind = "링크 오류" if any("undefined reference" in d for d in r["diags"]) else "컴파일 오류"
        parts.append(f"{kind}:")
        # 첫 오류 줄까지 보여 주되 최대 3줄 (앞의 경고가 많아도 첫 오류는 반드시 포함)
        first = next(i for i, d in enumerate(r["diags"]) if "error:" in d or "undefined reference" in d)
        parts += r["diags"][:first + 1][-3:]
        return "\n".join(parts)
    if r["diags"]:
        parts.append("컴파일 경고:")
        parts += r["diags"][:3]
    else:
        parts.append("컴파일은 성공.")
    if stdin:
        parts.append(f"입력: {show(stdin)}")
    if r["timeout"]:
        parts.append(f"실행 결과: {TIMEOUT}초 안에 끝나지 않음 (기대 출력: {show(expected)})")
    elif r["returncode"] and r["returncode"] < 0:
        sig = {-11: "Segmentation fault", -6: "Aborted", -8: "Floating point exception"}.get(r["returncode"], f"signal {-r['returncode']}")
        parts.append(f"실행 결과: {sig}로 비정상 종료 (출력: {show(r['stdout'])}, 기대 출력: {show(expected)})")
    else:
        parts.append(f"실행 결과: {show(r['stdout'])} (기대 출력: {show(expected)})")
    return "\n".join(parts)


def check_buggy(c, r):
    k = c["kind"]
    if k == "compile_error":
        return (not r["compiled"]) and any("error:" in d for d in r["diags"])
    if k == "link_error":
        return (not r["compiled"]) and any("undefined reference" in d for d in r["diags"])
    if not r["compiled"]:
        return False
    wrong = r["timeout"] or (r["returncode"] not in (0,)) or r["stdout"] != c["expected"]
    if k == "warning":
        return bool(r["diags"])  # 경고 사례는 실행 결과가 우연히 맞을 수도 있어 경고만 필수로 본다
    if k == "logic":
        return wrong
    raise ValueError(k)


def main():
    ids = [c["id"] for c in CASES]
    assert len(ids) == len(set(ids)) == 50, "사례 id는 50개, 중복 없음"
    out, log, failed = [], [], []
    with tempfile.TemporaryDirectory() as wd:
        for c in CASES:
            fname = f"{c['id'].lower()}.c"
            lines = c["code"].split("\n")
            assert 1 <= c["line_no"] <= len(lines), c["id"]
            fixed = apply_fixes(c["code"], c["fixes"])
            rb = build_and_run(c["code"], fname, c["stdin"], wd)
            rf = build_and_run(fixed, fname, c["stdin"], wd)
            ok_bug = check_buggy(c, rb)
            ok_fix = rf["compiled"] and not rf["diags"] and not rf["timeout"] and rf["returncode"] == 0 and rf["stdout"] == c["expected"]
            # 버그판 실행 결과가 기대 출력과 같은지 (warning 사례에서 결과가 우연히 맞는 경우를 표시)
            bug_output_ok = rb.get("compiled") and not rb.get("timeout") and rb.get("returncode") == 0 and rb.get("stdout") == c["expected"]
            status = "OK" if ok_bug and ok_fix else "FAIL"
            if status == "FAIL":
                failed.append(c["id"])
            res = result_text(rb, c["stdin"], c["expected"])
            log.append(f"=== {c['id']} [{c['kind']}] {c['category']} -> {status}"
                       f"  (버그판 판정 {'통과' if ok_bug else '실패'}, 수정판 {'통과' if ok_fix else '실패'}"
                       f"{', 버그판 출력이 우연히 기대와 같음' if bug_output_ok else ''})")
            log.append("[버그판 결과]\n" + res)
            if not ok_fix:
                log.append("[수정판 gcc 출력]\n" + rf.get("raw", "") + f"\n[수정판 실행] {show(rf.get('stdout', ''))}")
            log.append("[수정판 코드]\n" + fixed + "\n")
            fixed_lines = [l.strip() for _, _, new in c["fixes"] if new is not None for l in new.split("\n")]
            out.append(dict(
                id=c["id"], source="직접 작성(시험용)", kind=c["kind"], category=c["category"], concept=c["concept"],
                ub=c.get("ub", False), task=c["task"], code=c["code"], stdin=c["stdin"], expected_output=c["expected"],
                result=res, line_no=c["line_no"], diagnosis=c["diagnosis"].format(n=c["line_no"]),
                buggy_line=lines[c["line_no"] - 1].strip(), fixed_lines=fixed_lines, fixed_code=fixed,
                bug_output_matches_expected=bool(bug_output_ok),
            ))
    gcc_ver = subprocess.run(["gcc", "--version"], capture_output=True, text=True).stdout.splitlines()[0]
    os.makedirs(os.path.join(ROOT, "results", "test_cases"), exist_ok=True)
    with open(os.path.join(ROOT, "results", "test_cases", "test_cases_v1.json"), "w", encoding="utf-8") as f:
        json.dump(dict(version="v1", gcc=gcc_ver, flags=" ".join(GCC[1:]), count=len(out), cases=out), f, ensure_ascii=False, indent=1)
    head = [f"gcc: {gcc_ver} / 옵션: {' '.join(GCC[1:])} / 실행 제한 {TIMEOUT}초",
            f"통과 {50 - len(failed)}/50" + (f", 실패: {', '.join(failed)}" if failed else ""), ""]
    with open(os.path.join(ROOT, "results", "test_cases", "verify_log.txt"), "w", encoding="utf-8") as f:
        f.write("\n".join(head + log))
    print("\n".join(head))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())

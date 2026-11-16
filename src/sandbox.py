"""학생 C 코드 실행 격리 (2026-11-16, 김형근 결정: 실험 화면을 공개 주소로 열 때 비밀번호 + 실행 제한).
tutor.compile_and_run이 clang과 학생 프로그램을 아래 조건으로 돌리게 한다. 평가 실험(hint_ablation 등)은 이 모듈을 부르지 않으므로 그대로다.
- 권한 낮은 사용자(nobody, uid 65534)로 실행: root 파일·실험 기록(study_logs, 700으로 잠금)을 읽거나 지울 수 없다.
- 환경 변수 비움(env -i): 노트북에 들어 있을 수 있는 값이 넘어가지 않는다.
- 자원 제한(prlimit): CPU 시간, 메모리, 프로세스 수, 파일 크기, 열린 파일 수.
- 네트워크 차단(unshare -n): 런타임이 허용할 때만. 안 되면 setup()이 알려 준다.
- 실행이 끝날 때마다 nobody가 남긴 프로세스를 모두 끈다(백그라운드로 남아 GPU·CPU를 쓰지 못하게).
"""
import os, subprocess

import tutor

UID = 65534
ENV = ["env", "-i", "PATH=/usr/local/bin:/usr/bin:/bin", "HOME=/tmp", "LANG=C.UTF-8"]
USER = ["setpriv", f"--reuid={UID}", f"--regid={UID}", "--clear-groups"]
LIMIT_COMPILE = ["prlimit", "--cpu=20", "--as=2147483648", "--nproc=256", "--fsize=67108864", "--nofile=256", "--"]
LIMIT_RUN = ["prlimit", "--cpu=3", "--as=268435456", "--nproc=64", "--fsize=1048576", "--nofile=32", "--"]


def _works(cmd):
    try:
        return subprocess.run(cmd + ["true"], capture_output=True, timeout=10).returncode == 0
    except Exception:
        return False


def _prepare(d):
    os.chown(d, UID, UID)
    os.chmod(d, 0o700)
    os.chown(os.path.join(d, "prog.c"), UID, UID)


def _after():
    import time
    for _ in range(20):  # 끝날 때까지 잠깐 기다린다 (최대 약 1초)
        subprocess.run(["pkill", "-9", "-u", str(UID)], capture_output=True)
        if subprocess.run(["pgrep", "-u", str(UID)], capture_output=True).returncode != 0:
            return
        time.sleep(0.05)


def setup(protect=("study_logs",)):
    """격리를 켜고 실제로 켜진 항목을 돌려준다. root로 도는 Colab 런타임용."""
    if os.geteuid() != 0:
        raise RuntimeError("root 권한이 필요합니다 (Colab 런타임에서 실행하세요).")
    net = ["unshare", "-n", "--"] if _works(["unshare", "-n", "--"]) else []
    base = net + ENV + USER
    if not _works(base + LIMIT_RUN):
        raise RuntimeError("권한 낮은 사용자로 실행할 수 없습니다 (setpriv/prlimit 확인).")
    for p in protect:
        os.makedirs(p, exist_ok=True)
        os.chmod(p, 0o700)
    tutor.SANDBOX.update(compile=base + LIMIT_COMPILE, run=base + LIMIT_RUN, prepare=_prepare, after=_after)
    on = {"권한 낮은 사용자": True, "환경 변수 비움": True, "자원 제한": True, "네트워크 차단": bool(net),
          "남은 프로세스 정리": True, "실험 기록 폴더 잠금": True}
    print("실행 격리: " + ", ".join(f"{k} {'켜짐' if v else '안 됨(이 런타임에서 지원 안 함)'}" for k, v in on.items()))
    return on


def off():
    tutor.SANDBOX.update(compile=[], run=[], prepare=None, after=None)

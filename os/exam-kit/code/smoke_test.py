"""Run the coding bank's regression checks in temporary directories."""
from contextlib import contextmanager
import os
from pathlib import Path
import re
import signal
import socket
import subprocess as sp
from tempfile import TemporaryDirectory
import time

BIN = Path(__file__).resolve().parent


def run(name, *args, cwd, data=None, expected=0, timeout=5):
    proc = sp.run([BIN / name, *args], cwd=cwd, input=data, capture_output=True,
                  timeout=timeout)
    assert proc.returncode == expected, (name, proc.returncode, proc.stdout, proc.stderr)
    return proc.stdout


@contextmanager
def server(name, cwd):
    with sp.Popen([BIN / name], cwd=cwd, stdout=sp.DEVNULL, stderr=sp.PIPE) as proc:
        try:
            for _ in range(100):
                if proc.poll() is not None:
                    raise RuntimeError(proc.stderr.read().decode())
                try:
                    with socket.create_connection(("127.0.0.1", 8080), timeout=.1):
                        break
                except OSError:
                    time.sleep(.02)
            else:
                raise RuntimeError(f"{name} never listened on port 8080")
            yield
        finally:
            if proc.poll() is None:
                proc.terminate()
                try:
                    proc.wait(timeout=2)
                except sp.TimeoutExpired:
                    proc.kill()


def test_files(tmp):
    source = tmp / "input"
    text = b"ABC def\n\n" + b"x" * 5000 + b"ERROR\n4\n5\nerror last"
    source.write_bytes(text)
    assert run("head5", "input", cwd=tmp) == text.rsplit(b"\n", 1)[0] + b"\n"
    assert run("head5", "-n", "0", "input", cwd=tmp) == b""
    assert run("head5", "-n", "2", "input", cwd=tmp) == b"ABC def\n\n"
    run("head5", "-n", "-1", "input", cwd=tmp, expected=1)
    assert run("cat_mini", "input", cwd=tmp) == text
    assert run("fd_offsets", "input", cwd=tmp) == b"A\nB\nA\n"
    assert b"Lines: 5" in run("fileinfo", "input", cwd=tmp)
    assert run("wc_mini", "input", cwd=tmp) == f"5 7 {len(text)} input\n".encode()
    matches = run("mygrep", "error", "input", cwd=tmp)
    assert matches.startswith(b"3: " + b"x" * 5000) and matches.endswith(b"6: error last\n")
    run("mycp", "input", "copy", cwd=tmp)
    assert (tmp / "copy").read_bytes() == text
    os.link(source, tmp / "same")
    run("mycp", "input", "same", cwd=tmp, expected=1)
    assert source.read_bytes() == text
    run("touch_mini", "input", "empty", cwd=tmp)
    assert source.read_bytes() == text and (tmp / "empty").stat().st_size == 0
    assert run("pwd_mini", cwd=tmp).strip() == os.fsencode(tmp)
    assert run("student_file", cwd=tmp).startswith(b"Contents of student.txt:\nName:")
    run("mkdir_mini", "tree", cwd=tmp)
    run("mkdir_mini", "tree/sub", cwd=tmp)
    (tmp / "tree/sub/leaf").write_bytes(b"12345")
    (tmp / "tree/dangling").symlink_to("missing")
    (tmp / "tree/sub/back").symlink_to("..")
    (tmp / "tree/.hidden").touch()
    assert b"dangling -> missing" in run("myls", "tree", cwd=tmp)
    assert run("recursive_count", "tree", cwd=tmp) == b"1 regular entries, 5 bytes\n"
    run("mymv", "input", "copy", cwd=tmp, expected=1)
    run("mymv", "input", "moved", cwd=tmp)
    assert (tmp / "moved").stat().st_ino == (tmp / "same").stat().st_ino
    run("mymv", "tree/dangling", "moved_link", cwd=tmp)
    assert (tmp / "moved_link").is_symlink()
    assert b"dangling symlink" in run("links_demo", cwd=tmp)
    run("rm_mini", "empty", cwd=tmp)
    run("mkdir_mini", "emptydir", cwd=tmp)
    run("rmdir_mini", "emptydir", cwd=tmp)


def test_ipc(tmp):
    assert b"product = 21" in run("pipe_arith", cwd=tmp, data=b"7 3\n")
    for name in ("bounded_buffer", "posix_ring"):
        assert b"210" in run(name, cwd=tmp)
    (tmp / "shmfile").touch()
    out = run("job_generator", cwd=tmp,
              data=b"4\n101 2 1\n102 9 1\n103 5 1\n104 9 1\n")
    segment = re.search(rb"segment (\d+)", out)[1].decode()
    try:
        out = run("job_scheduler", cwd=tmp, timeout=10)
        assert re.findall(rb"Running Job (\d+)", out) == [b"102", b"104", b"103", b"101"]
    finally:
        sp.run(["ipcrm", "-m", segment], capture_output=True, check=False)


def test_network(tmp):
    with server("tcp_unit_server", tmp):
        out = run("tcp_unit_client", "127.0.0.1", cwd=tmp,
                  data=b"CM_TO_M 250\nGARBAGE 1\nEXIT\n")
        assert b"2.50 m" in out and b"ERR" in out and b"Session terminated" in out
        with socket.create_connection(("127.0.0.1", 8080), timeout=2) as sock:
            sock.sendall(b"KG_TO_")
            sock.sendall(b"G 2\nM_TO_KM 5000\nEXIT\n")
            with sock.makefile("rb") as stream:
                assert b"2000.00" in stream.readline()
                assert b"5.00 km" in stream.readline()
                assert b"Session terminated" in stream.readline()

    binary = bytes(range(256)) * 80
    (tmp / "binary").write_bytes(binary)
    (tmp / "zero").touch()
    with server("file_server", tmp):
        out = run("file_client", "127.0.0.1", cwd=tmp, data=(
            b"1\nbad-local-name\n1\nbinary\n2\nmissing\n2\nbinary\n"
            b"1\nzero\n2\nzero\n3\n"
        ))
        assert b"not found" in out
    for name, content in (("binary", binary), ("zero", b"")):
        assert (tmp / "server_storage" / name).read_bytes() == content
        assert (tmp / ("downloaded_" + name)).read_bytes() == content

    assert len(run("capture_child", "seq", "1", "30000", cwd=tmp).splitlines()) == 30000
    (tmp / "bad.c").write_text("int main(void) { return 0 }\n")
    assert b"error:" in run("capture_child", "cc", "-fsyntax-only", "bad.c",
                           cwd=tmp, expected=1)
    for name in ("signal_control", "signal_task4"):
        with sp.Popen([BIN / name], cwd=tmp, text=True,
                      stdout=sp.PIPE, stderr=sp.PIPE) as proc:
            try:
                time.sleep(.15)
                proc.send_signal(signal.SIGUSR1)
                time.sleep(1.15)
                proc.send_signal(signal.SIGUSR2)
                time.sleep(1.15)
                proc.send_signal(signal.SIGINT)
                time.sleep(.15)
                proc.terminate()
                out, err = proc.communicate(timeout=4)
                assert proc.returncode == 0 and "SIGINT: continuing" in err
                assert re.search(r"State: PAUSED.*State: RUNNING", out, re.S)
            finally:
                if proc.poll() is None:
                    proc.kill()


def test_sync(tmp):
    for name in ("race_condition", "race_no_delay", "version_b", "peterson_no_wait"):
        assert b"Observed" in run(name, cwd=tmp)
    # C can complete or deadlock. GNU timeout signals the whole process group.
    result = sp.run(["timeout", ".3s", BIN / "version_c"], cwd=tmp, capture_output=True)
    assert result.returncode in (0, 124)
    for name, expected in (("version_a", 2000), ("peterson", 2000),
                           ("mutex_counter", 2000), ("bakery", 30000)):
        assert re.search(rb"Observed[^:]*: " + str(expected).encode() + rb"\n", run(name, cwd=tmp))
    out = run("dining_sem", cwd=tmp)
    assert b"Observed meals: 100" in out and re.search(rb"Largest eating-now value: [12]\n", out)
    assert b"Deadlocked processes: none" in run("deadlock_detect", cwd=tmp)
    assert b"P1 P2 P3" in run("deadlock_detect", "scanner", cwd=tmp)
    assert b"Killing P1" in run("deadlock_recovery3", cwd=tmp)
    assert b"P2 P4 P5 P7" in run("deadlock_recovery", "detect", cwd=tmp)
    assert b"Killing P4" in run("deadlock_recovery", cwd=tmp)
    assert b"GRANTED" in run("bankers_safety", cwd=tmp)
    assert b"POSTPONED" in run("bankers_safety", "unsafe", cwd=tmp)
    assert b"POSTPONED" in run("bankers_safety", "0", "1", cwd=tmp)
    multi = run("bankers_multi", cwd=tmp)
    assert b"B asks: GRANTED" in multi and b"E asks: DENIED" in multi
    out = run("bankers_request", cwd=tmp)
    assert re.findall(rb"^ (GRANTED|WAIT|DENIED|ERROR):", out, re.M) == [
        b"GRANTED", b"WAIT", b"DENIED", b"ERROR"
    ]
    assert b"Final Available: 2 3 0" in out
    assert run("philosophers_flock", "fix", cwd=tmp, timeout=10).count(b"EATING") == 15
    assert b"0 of 5 philosophers finished -> DEADLOCK" in run(
        "philosophers_flock", cwd=tmp, expected=1, timeout=12
    )


if __name__ == "__main__":
    for test in (test_files, test_ipc, test_network, test_sync):
        with TemporaryDirectory(prefix="os-exam-") as temp:
            test(Path(temp).resolve())
        print(f"{test.__name__}: PASS", flush=True)

"""Run a headless FCEUX job with a bounded, private process lifetime."""

import ctypes
import math
import os
import signal
import subprocess
import sys
import time


def audit_complete(events):
    lines = events.read_text().rstrip().splitlines() if events.exists() else []
    return bool(lines) and lines[-1] == 'complete'


def bind_to_parent(owner, signum):
    if sys.platform != 'linux':
        return
    prctl = ctypes.CDLL(None, use_errno=True).prctl
    if prctl(1, int(signum), 0, 0, 0):  # PR_SET_PDEATHSIG
        error = ctypes.get_errno()
        raise OSError(error, os.strerror(error))
    if os.getppid() != owner:
        os._exit(128 + int(signum))


def signal_group(process, signum):
    try:
        os.killpg(process.pid, signum)
    except ProcessLookupError:
        return False
    return True


def run_emulator(command, *, env, out, timeout, stall_timeout=None):
    limits = [('timeout', timeout)]
    if stall_timeout is not None:
        limits.append(('stall timeout', stall_timeout))
    for name, seconds in limits:
        if seconds is None or not math.isfinite(seconds) or seconds <= 0:
            raise ValueError(f'Emulator {name} must be finite and positive')
    events = out / 'events.txt'
    output = out / 'emulator.log'
    environment = dict(env, QT_QPA_PLATFORM='offscreen', SDL_VIDEODRIVER='dummy',
                       SDL_AUDIODRIVER='dummy')
    environment.pop('FCEUX_HOME', None)
    owner = os.getpid()

    def bind_to_owner():
        # A killed Python supervisor cannot run cleanup. On Linux the kernel
        # then kills the direct FCEUX process, including its emulation threads.
        bind_to_parent(owner, signal.SIGKILL)

    def interrupt(signum, _frame):
        raise SystemExit(128 + signum)

    old_handlers = {s: signal.signal(s, interrupt) for s in (signal.SIGTERM, signal.SIGHUP)}
    process = None
    try:
        with output.open('w') as log:
            process = subprocess.Popen(command, env=environment, stdout=log,
                                       stderr=subprocess.STDOUT, start_new_session=True,
                                       preexec_fn=bind_to_owner if sys.platform == 'linux' else None)
            started = last_progress = time.monotonic()
            progress = None
            with output.open('rb') as stderr:
                while process.poll() is None and not audit_complete(events):
                    now = time.monotonic()
                    if b'Lua thread bombed out:' in stderr.read():
                        raise RuntimeError(f'Emulator Lua failure; inspect {output}')
                    if now - started >= timeout:
                        raise RuntimeError(f'Emulator timed out after {timeout:g}s; inspect {out}')
                    if stall_timeout is not None:
                        current = events.stat().st_size if events.exists() else 0
                        if current != progress:
                            progress, last_progress = current, now
                        if now - last_progress >= stall_timeout:
                            raise RuntimeError(f'Emulator reported no progress for {stall_timeout:g}s; inspect {out}')
                    time.sleep(0.05)
    finally:
        try:
            if process is not None:
                signal_group(process, signal.SIGTERM)
                grace = time.monotonic() + 1
                try:
                    process.wait(timeout=1)
                except subprocess.TimeoutExpired:
                    pass
                while signal_group(process, 0) and time.monotonic() < grace:
                    time.sleep(0.05)
                signal_group(process, signal.SIGKILL)
                process.wait(timeout=5)
        finally:
            for signum, handler in old_handlers.items():
                signal.signal(signum, handler)
    return process.returncode

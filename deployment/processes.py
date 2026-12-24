"""Portable process shutdown helpers for the Linux hosting environment."""
import signal
import subprocess
import time


class StopFlag:
    requested = False

    def install(self):
        signal.signal(signal.SIGTERM, self.request)
        signal.signal(signal.SIGINT, self.request)

    def request(self, *_):
        self.requested = True


def stop_processes(processes, timeout=20):
    """Terminate and reap children without leaving background workers running."""
    for proc in processes:
        if proc.poll() is None:
            proc.terminate()
    deadline = time.monotonic() + timeout
    for proc in processes:
        try:
            proc.wait(timeout=max(0, deadline - time.monotonic()))
        except subprocess.TimeoutExpired:
            proc.kill()
            proc.wait()

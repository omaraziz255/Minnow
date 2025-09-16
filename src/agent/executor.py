"""
Minnow Agent Executor
"""
import os
import pathlib
import subprocess
import shlex
import threading
import signal

LOG_DIR = os.environ.get("MINNOW_LOG_DIR", "./_minnow_logs")
pathlib.Path(LOG_DIR).mkdir(parents=True, exist_ok=True)

class LocalExecutor:
    """Local Executor"""
    def __init__(self):
        self._lock = threading.Lock()
        self._procs: dict[int, subprocess.Popen] = {} # job_id -> subprocess.Popen

    def run(self, job_id: int, cmd: str, env: dict) -> subprocess.Popen:
        """Run a command"""
        # simple stdout/stderr to files
        out_path = os.path.join(LOG_DIR, f"{job_id}.out")
        err_path = os.path.join(LOG_DIR, f"{job_id}.err")
        proc = subprocess.Popen(
            cmd if isinstance(cmd, list) else cmd,
            stdout=open(out_path, "ab"), stderr=open(err_path, "ab"), env={**os.environ, **env},
            start_new_session=True,  # Start new Process Group
            shell=True  # Execute through shell to handle && and other operators
            )
        with self._lock:
            self._procs[job_id] = proc
        return proc

    def kill(self, job_id: int) -> bool:
        """Kill a job"""
        with self._lock:
            proc = self._procs.get(job_id)
        if not proc:
            return False
        try:
            # Graceful then hard kill
            proc.terminate()
            proc.wait(timeout=5.0)
        except (subprocess.TimeoutExpired, ProcessLookupError, OSError):
            try:
                os.killpg(proc.pid, signal.SIGKILL)
            except (ProcessLookupError, OSError):
                proc.kill()
        finally:
            with self._lock:
                self._procs.pop(job_id, None)
        return True

    def done(self, job_id: int):
        """Done"""
        with self._lock:
            self._procs.pop(job_id, None)

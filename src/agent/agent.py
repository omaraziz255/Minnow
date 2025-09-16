"""
Minnow Agent
"""
import os
import time
import threading
from typing import Dict
import httpx
from src.agent.inventory import collect_inventory
from src.agent.executor import LocalExecutor

CONTROLLER_URL = os.environ.get("MINNOW_CONTROLLER_URL", "http://127.0.0.1:8001")
AGENT_VERSION = "0.1.0"
HB_INTERVAL_S = int(os.environ.get("MINNOW_HB_INTERVAL_S", "5"))
MAX_PARALLEL = int(os.environ.get("MINNOW_MAX_PARALLEL", "8")) # Simple cap

ex = LocalExecutor()
running_threads: Dict[int, threading.Thread] = {} # job_id -> thread
lock = threading.Lock()

def post_heartbeat(client: httpx.Client) -> None:
    """Post Heartbeat"""
    payload = collect_inventory()
    payload["agent_version"] = AGENT_VERSION
    with lock:
        payload["features"]["running_jobs"] = str(len(running_threads))
    r = client.post(f"{CONTROLLER_URL}/api/v1/nodes/heartbeat", json=payload, timeout=5.0)
    r.raise_for_status()

def _report(client: httpx.Client, name: str, job_id: int, event: str,
            exit_code: int | None = None, reason: str | None = None) -> None:
    """Report"""
    try:
        client.post(f"{CONTROLLER_URL}/api/v1/agents/{name}/events",
        json={"job_id": job_id, "event": event, "exit_code": exit_code, "reason": reason},
        timeout=5.0)
    except (httpx.HTTPError, httpx.TimeoutException, httpx.ConnectError):
        pass

def _run_one(client: httpx.Client, node_name: str, it: dict) -> None:
    job_id = it["job_id"]
    cmd = it["cmd"]
    env = it.get("env", {})
    limit = int(it.get("time_limit_s", 0) or 0)
    try:
        cr = client.post(f"{CONTROLLER_URL}/api/v1/agents/{node_name}/launched",
        json={"job_id": job_id}, timeout=5.0)
        if cr.status_code != 200:
            return

        _report(client, node_name, job_id, "started")

        proc = ex.run(job_id=job_id, cmd=cmd, env=env)
        start = time.time()
        while True:
            ret = proc.poll()
            if ret is not None:
                ex.done(job_id)
                _report(client, node_name, job_id, "completed" if ret == 0 else "failed",
                exit_code=ret,reason=None if ret == 0 else f"Exit Code: {ret}")
                break
            if limit and (time.time() - start) > limit:
                ex.kill(job_id)
                _report(client, node_name, job_id, "failed",
                        exit_code=124, reason="Time Limit Exceeded")
                break

            # Check if job has been cancelled (less frequent check to reduce API calls)
            try:
                job_r = client.get(f"{CONTROLLER_URL}/api/v1/jobs/{job_id}", timeout=1.0)
                if job_r.status_code == 200:
                    job_data = job_r.json()
                    if job_data.get("state") == "cancelled":
                        ex.kill(job_id)
                        _report(client, node_name, job_id, "cancelled",
                                exit_code=137, reason="Cancelled by user")
                        break
            except (httpx.HTTPError, httpx.TimeoutException, httpx.ConnectError):
                # If we can't check the state, continue running
                pass

            time.sleep(3.0)  # Check every 3 seconds instead of 5
    finally:
        with lock:
            running_threads.pop(job_id, None)

def poll_and_launch(client: httpx.Client) -> None:
    """Poll and Launch"""
    name = collect_inventory()["name"]
    r = client.get(f"{CONTROLLER_URL}/api/v1/agents/{name}/launches", timeout=5.0)
    if r.status_code == 200:
        launches = r.json()
        for it in launches:
            with lock:
                if it["job_id"] in running_threads or len(running_threads) >= MAX_PARALLEL:
                    continue
                t = threading.Thread(target=_run_one, args=(client, name, it), daemon=True)
                running_threads[it["job_id"]] = t
                t.start()

def poll_and_kill(client: httpx.Client) -> None:
    """Poll and Kill"""
    name = collect_inventory()["name"]
    rk = client.get(f"{CONTROLLER_URL}/api/v1/agents/{name}/kills", timeout=5.0)
    if rk.status_code != 200:
        return
    kills = rk.json()
    for k in kills:
        job_id = k["job_id"]
        if ex.kill(job_id):
            # Since we fixed the event handler to preserve cancelled state,
            # we can safely report as cancelled for all kills from the kill queue
            # The controller will determine the correct final state
            _report(client, name, job_id, "cancelled", exit_code=137, reason="Cancelled by user")

def main():
    """Main"""
    backoff = 1.5
    attempt = 0
    with httpx.Client() as client:
        while True:
            try:
                post_heartbeat(client)
                poll_and_launch(client)
                poll_and_kill(client)
                attempt = 0 # Reset attempt on success
                time.sleep(HB_INTERVAL_S)
            except (httpx.HTTPError, httpx.TimeoutException, httpx.ConnectError) as e:
                attempt += 1
                delay = min(30.0, HB_INTERVAL_S * (backoff ** attempt))
                print(f"[agent] loop failed (attempt {attempt}): {e}, \
                retrying in {delay:.1f} s")
                time.sleep(delay)

if __name__ == "__main__":
    main()

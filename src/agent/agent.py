"""
Minnow Agent
"""
import os
import time
import httpx
from src.agent.inventory import collect_inventory

CONTROLLER_URL = os.environ.get("MINNOW_CONTROLLER_URL", "http://127.0.0.1:8001")
AGENT_VERSION = "0.1.0"
HB_INTERVAL_S = int(os.environ.get("MINNOW_HB_INTERVAL_S", "5"))

def post_heartbeat(client: httpx.Client) -> None:
    """Post Heartbeat"""
    payload = collect_inventory()
    payload["agent_version"] = AGENT_VERSION
    r = client.post(f"{CONTROLLER_URL}/api/v1/nodes/heartbeat", json=payload, timeout=5.0)
    r.raise_for_status()

def main():
    """Main"""
    backoff = 1.5
    attempt = 0
    with httpx.Client() as client:
        while True:
            try:
                post_heartbeat(client)
                attempt = 0 # Reset attempt on success
                time.sleep(HB_INTERVAL_S)
            except (httpx.HTTPError, httpx.TimeoutException, httpx.ConnectError) as e:
                attempt += 1
                delay = min(30.0, HB_INTERVAL_S * (backoff ** attempt))
                print(f"[agent] heartbeat failed (attempt {attempt}): {e}, \
                retrying in {delay:.1f} s")
                time.sleep(delay)

if __name__ == "__main__":
    main()

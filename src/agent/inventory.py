"""
Minnow Agent Inventory
"""
import os
import subprocess
import psutil

def bytes_to_mb(x: int) -> int:
    """Convert bytes to MB"""
    return int(x / (1024 * 1024))

def get_hostname() -> str:
    """Get hostname"""
    # Allow override via environment variable for testing multiple agents on the same host
    return os.environ.get("MINNOW_NODE_NAME") or os.uname().nodename

def gpu_info():
    """
    Return (gpus_total: int, gpu_labels: list[str]). If nvidia-smi is not available, return (0, []).
    """
    try:
        out = subprocess.check_output(
            ["nvidia-smi", "--query-gpu=name" , "--format=csv,noheader"],
            stderr=subprocess.DEVNULL,
            timeout=2.0,
        ).decode("utf-8", "ignore")
        names = [line.strip() for line in out.splitlines() if line.strip()]
        return len(names), list(set(names)) # Only returns unique labels
    except (subprocess.CalledProcessError, subprocess.TimeoutExpired,
    FileNotFoundError, UnicodeDecodeError):
        return 0, []

def collect_inventory():
    """Collect inventory"""
    vm = psutil.virtual_memory()
    mem_total_mb = bytes_to_mb(vm.total)

    #Logical Cores: This can be switched to physical cores by setting logical=False
    cpus_total = psutil.cpu_count(logical=True) or 1

    gpus_total, gpu_labels = gpu_info()
    gpu_type = gpu_labels[0] if gpu_labels else ""

    features = {
        "gpu": "true" if gpus_total > 0 else "false",
        "gpu_type": gpu_type,
        "hostname": get_hostname(),
    }

    return {
        "name": get_hostname(),
        "cpus_total": cpus_total,
        "mem_total_mb": mem_total_mb,
        "gpus_total": gpus_total,
        "gpu_labels": gpu_labels,
        "features": features,
    }

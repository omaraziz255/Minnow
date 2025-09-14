"""Minnow Config"""
import os
from typing import Dict, Any, List
from dataclasses import dataclass
import yaml

def _load_yaml(path: str) -> Dict[str, Any]:
    """Load YAML file"""
    if not os.path.exists(path):
        return {}
    with open(path, "r", encoding="utf-8") as f:
        return yaml.safe_load(f) or {}

@dataclass
class ClusterConfig:
    """Cluster Config"""
    heartbeat_timeout_s: int = 20
    scheduler_loop_ms: int = 200
    default_partition: str = "cpu"

@dataclass
class PartitionCfg:
    """Partition Config"""
    name: str
    node_selector: str = "*"
    qos_default: str = "normal"
    priority_weight: float = 1.0

@dataclass
class Settings:
    """Settings"""
    cluster: ClusterConfig
    partitions: List[PartitionCfg]

def load_settings(cluster_path: str = "configs/cluster.yaml",
                  parts_path: str = "configs/partitions.yaml") -> Settings:
    """Load Settings"""
    c = _load_yaml(cluster_path)
    p = _load_yaml(parts_path)

    cluster = ClusterConfig(
        heartbeat_timeout_s=
        int(os.environ.get("MINNOW_HEARTBEAT_TIMEOUT_S", c.get("heartbeat_timeout_s", 20))),
        scheduler_loop_ms=int(c.get("scheduler_loop_ms", 200)),
        default_partition=c.get("default_partition", "cpu")
    )

    parts = []
    for it in (p.get("partitions") or []):
        parts.append(PartitionCfg(
            name=it["name"],
            node_selector=it.get("node_selector", "*"),
            qos_default=it.get("qos_default", "normal"),
            priority_weight=float(it.get("priority_weight", 1.0))
        ))

    return Settings(cluster=cluster, partitions=parts)

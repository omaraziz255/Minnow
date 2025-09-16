"""
Minnow Core Models
"""
from enum import Enum
from typing import Optional, List, Dict
from datetime import datetime, timezone
from sqlmodel import SQLModel, Field, Column, JSON

# --- Enums ---
class NodeState(str, Enum):
    """Node State"""
    IDLE = "idle"
    ALLOCATED = "allocated"
    DRAINING = "draining"
    DOWN = "down"

class JobState(str, Enum):
    """Job State"""
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"

# --- Tables ---
class Node(SQLModel, table=True):
    """Node Table"""
    id: Optional[int] = Field(default=None, primary_key=True)
    name:str = Field(index=True, unique=True)
    state:NodeState = Field(default=NodeState.DOWN, index=True)

    cpus_total: int = 0
    cpus_alloc: int = 0
    mem_total_mb: int = 0
    mem_alloc_mb: int = 0
    gpus_total: int = 0
    gpus_alloc: int = 0

    #labels/features
    gpu_labels: List[str] = Field(default_factory=list, sa_column=Column(JSON))
    features: Dict[str, str] = Field(default_factory=dict, sa_column=Column(JSON))

    agent_version: Optional[str] = None
    last_heartbeat_at: Optional[datetime] = Field(default=None, index=True)


class Job(SQLModel, table=True):
    """Job Table"""
    id: Optional[int] = Field(default=None, primary_key=True)
    name: str = "job"
    user: str = Field(index=True)
    partition: str = Field(default="cpu", index=True)

    state: JobState = Field(default=JobState.PENDING, index=True)

    # requested resources
    cpus: int = 1
    mem_mb: int = 1024
    gpus: int = 0

    time_limit_s: int = 3600
    constraint_expr: Optional[str] = None

    cmd: str
    env: Dict[str, str] = Field(default_factory=dict, sa_column=Column(JSON))

    submitted_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc), index=True)
    started_at: Optional[datetime] = None
    finished_at: Optional[datetime] = None
    exit_code: Optional[int] = None
    reason: Optional[str] = None
    assigned_node: Optional[str] = None
    launched: bool = False

class Partition(SQLModel, table=True):
    """Partition Table"""
    id: Optional[int] = Field(default=None, primary_key=True)
    name: str = Field(index=True, unique=True)
    node_selector: str = "*"
    qos_default: str = "normal"
    priority_weight: float = 1.0
"""
Minnow Controller Schemas
"""
from typing import List, Dict, Optional
from pydantic import BaseModel, Field

class NodeHeartBeatIn(BaseModel):
    """Node Heartbeat In"""
    name: str = Field(..., min_length=1)
    cpus_total: int
    mem_total_mb: int
    gpus_total: int = 0
    gpu_labels: List[str] = []
    features: Dict[str, str] = {}
    agent_version: Optional[str] = None

class NodeOut(BaseModel):
    """Node Out"""
    name: str
    state: str
    cpus_total: int
    cpus_alloc: int
    mem_total_mb: int
    mem_alloc_mb:int
    gpus_total: int
    gpus_alloc: int
    gpu_labels: List[str]
    features: Dict[str, str]

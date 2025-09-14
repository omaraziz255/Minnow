"""
Minnow Controller Schemas Jobs
"""
from typing import Optional, Dict
from pydantic import BaseModel, Field


class JobIn(BaseModel):
    """Job In"""
    name: str = Field(default="job")
    user: str
    partition: str = Field(default="cpu")
    cpus: int = Field(default=1, ge=1)
    mem_mb: int = Field(default=1024, ge=1)
    gpus: int = Field(default=0, ge=0)
    time_limit_s: int = Field(default=3600, ge=1)
    constraint_expr: Optional[str] = None
    cmd: str
    env: Dict[str, str] = Field(default_factory=dict)


class JobOut(BaseModel):
    """Job Out"""
    id: int
    name: str
    user: str
    partition: str
    state: str
    cpus: int
    mem_mb: int
    gpus: int
    time_limit_s: int
    constraint_expr: Optional[str]
    cmd: str
    submitted_at: str
    started_at: Optional[str]
    finished_at: Optional[str]
    exit_code: Optional[int]
    reason: Optional[str]
    
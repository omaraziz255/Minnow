"""
Minnow Controller Routes Agent
"""
from __future__ import annotations
from datetime import datetime, timezone
from typing import List, Optional
from pydantic import BaseModel
from fastapi import APIRouter, HTTPException
from sqlmodel import select
from src.controller.runtime import KILL_QUEUE
from src.core.models import Node, Job, JobState
from src.core.store import get_session



router = APIRouter(prefix="/api/v1/agents", tags=["agents"])

class LaunchItem(BaseModel):
    """Launch Item"""
    job_id: int
    cmd: str
    env: dict
    cpus: int
    mem_mb: int
    gpus: int
    time_limit_s: int

@router.get("/{node_name}/launches", response_model=List[LaunchItem])
def get_launches(node_name: str):
    """Get Launches"""
    with get_session() as s:
        _n = s.exec(select(Node).where(Node.name == node_name)).first()
        if not _n:
            raise HTTPException(status_code=404, detail="Node not registered")

        jobs = s.exec(
            select(Job)
            .where(Job.assigned_node == node_name)
            .where(Job.state == JobState.RUNNING)
            .where(Job.launched == False)   # pylint: disable=C0121
            .order_by(Job.submitted_at)
        ).all()

        return [LaunchItem(job_id=j.id, cmd=j.cmd, env=j.env,
            cpus=j.cpus, mem_mb=j.mem_mb, gpus=j.gpus, time_limit_s=j.time_limit_s)
            for j in jobs]

class ClaimIn(BaseModel):
    """Claim In"""
    job_id: int

@router.post("/{node_name}/launched")
def mark_launched(node_name: str, payload: ClaimIn):
    """Mark Launched"""
    with get_session() as s:
        j = s.get(Job, payload.job_id)
        if not j or j.assigned_node != node_name or j.state != JobState.RUNNING:
            raise HTTPException(status_code=404, detail="Can not claim job")
        if j.launched:
            return {"ok": True}
        j.launched = True
        s.add(j)
        s.commit()
        return {"ok": True}

class EventIn(BaseModel):
    """Event In"""
    job_id: int
    event: str  # "started | completed | failed"
    exit_code: Optional[int] = None
    reason: Optional[str] = None
    rss_mb: Optional[int] = None

@router.post("/{node_name}/events")
def job_event(node_name: str, ev: EventIn):
    """Post Event"""
    with get_session() as s:
        j = s.get(Job, ev.job_id)
        if not j or j.assigned_node != node_name:
            raise HTTPException(status_code=404, detail="Job not found on this node")

        if ev.event == "started":
            # Already marked running, nothing critical to do
            pass
        elif ev.event in ("completed", "failed", "cancelled"):
            # Free Resources on Node
            n = s.exec(select(Node).where(Node.name == node_name)).first()
            if n:
                n.cpus_alloc = max(0, n.cpus_alloc - j.cpus)
                n.mem_alloc_mb = max(0, n.mem_alloc_mb - j.mem_mb)
                n.gpus_alloc = max(0, n.gpus_alloc - j.gpus)
                s.add(n)

            # Don't override cancelled jobs - they should stay cancelled
            if j.state == JobState.CANCELLED:
                # Job was already cancelled, just update finish time and exit code
                j.finished_at = datetime.now(timezone.utc)
                j.exit_code = ev.exit_code
                # Keep the original cancellation reason
                s.add(j)
            else:
                # Set job state based on event
                if ev.event == "completed":
                    j.state = JobState.COMPLETED
                elif ev.event == "cancelled":
                    j.state = JobState.CANCELLED
                else:  # failed
                    j.state = JobState.FAILED

                j.finished_at = datetime.now(timezone.utc)
                j.exit_code = ev.exit_code
                j.reason = ev.reason or ev.event
                s.add(j)
        else:
            raise HTTPException(status_code=400, detail="Unknown event")

        s.commit()
        return {"ok": True}

class KillPullOut(BaseModel):
    """Kill Pull Out"""
    job_id: int

@router.get("/{node_name}/kills", response_model=List[KillPullOut])
def pull_kills(node_name: str):
    """Pull Kills"""
    # Pop all Pending Kills for this node and return them once
    dq = KILL_QUEUE[node_name]
    if not dq:
        return []
    ids = list(dq)
    dq.clear()
    return [KillPullOut(job_id=id) for id in ids]

"""
Minnow Controller Routes Jobs
"""
from typing import Optional, List
from fastapi import APIRouter, Query, HTTPException
from sqlmodel import select
from src.core.models import Job, JobState
from src.controller.schemas_jobs import JobOut, JobIn
from src.core.store import get_session

router = APIRouter(prefix="/api/v1/jobs", tags=["jobs"])

def _to_out(j: Job) -> JobOut:
    """Convert Job to JobOut"""
    return JobOut(
        id=j.id,
        name=j.name,
        user=j.user,
        partition=j.partition,
        state=j.state.value,
        cpus=j.cpus,
        mem_mb=j.mem_mb,
        gpus=j.gpus,
        time_limit_s=j.time_limit_s,
        constraint_expr=j.constraint_expr,
        cmd=j.cmd,
        submitted_at=j.submitted_at.isoformat() if j.submitted_at else None,
        started_at=j.started_at.isoformat() if j.started_at else None,
        finished_at=j.finished_at.isoformat() if j.finished_at else None,
        exit_code=j.exit_code,
        reason=j.reason,
    )

@router.post("", response_model=JobOut)
def submit_job(payload: JobIn) :
    """Submit Job"""
    with get_session() as sess:
        job = Job(
            name=payload.name,
            user=payload.user,
            partition=payload.partition,
            state=JobState.PENDING,
            cpus=payload.cpus,
            mem_mb=payload.mem_mb,
            gpus=payload.gpus,
            time_limit_s=payload.time_limit_s,
            constraint_expr=payload.constraint_expr,
            cmd=payload.cmd,
            env=payload.env,
        )
        sess.add(job)
        sess.commit()
        sess.refresh(job)
        return _to_out(job)

@router.get("", response_model=List[JobOut])
def list_jobs(state: Optional[str] = Query(default=None, description="pending | running | completed | failed | cancelled")):
    """List Jobs"""
    with get_session() as sess:
        stmt = select(Job)
        if state:
            try:
                st = JobState(state)
            except ValueError:
                raise HTTPException(status_code=400, detail="Invalid state")
            stmt = stmt.where(Job.state == st)
        jobs = sess.exec(stmt.order_by(Job.submitted_at.desc())).all()
        return [_to_out(j) for j in jobs]

@router.get("/{job_id}", response_model=JobOut)
def get_job(job_id: int):
    """Get Job"""
    with get_session() as sess:
        j = sess.get(Job, job_id)
        if not j:
            raise HTTPException(status_code=404, detail="Job not found")
        return _to_out(j)

@router.post("/{job_id}/cancel", response_model=JobOut)
def cancel_job(job_id: int):
    """Cancel Job"""
    with get_session() as sess:
        j = sess.get(Job, job_id)
        if not j:
            raise HTTPException(status_code=404, detail="Job not found")
        if j.state in (JobState.COMPLETED, JobState.FAILED, JobState.CANCELLED):
            return _to_out(j)
        if j.state == JobState.RUNNING:
            # There is no executor yet to cancel the job
            raise HTTPException(status_code=400, detail="Can not cancel running job (not implemented yet)")
        j.state = JobState.CANCELLED
        sess.add(j)
        sess.commit()
        sess.refresh(j)
        return _to_out(j)

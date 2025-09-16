"""
Minnow Scheduler Loop
"""
import time
import threading
from datetime import datetime, timezone
from sqlmodel import select
from src.core.models import Job, JobState, Node, NodeState, Partition
from src.core.store import get_session
from src.controller.placement_utils import parse_kv_and, match_kv, match_partition_selector

LOOP_INTERVAL = 2.0 # seconds (later from config)

def scheduler_tick():
    """Scheduler Tick"""
    with get_session() as sess:
        #FCFS = Oldest Pending Job First
        jobs = sess.exec(
            select(Job).where(Job.state == JobState.PENDING).order_by(Job.submitted_at)
        ).all()
        if not jobs:
            return
        nodes = sess.exec(select(Node).where(Node.state == NodeState.IDLE)).all()
        if not nodes:
            return

        parts = {p.name: p for p in sess.exec(select(Partition)).all()}

        for job  in jobs:
            part = parts.get(job.partition)
            if not part:
                # Partition Removed? Mark Reason and Skip
                job.reason = f"Partition {job.partition} not found"
                sess.add(job)
                continue

            # Precompute Job Constraints
            job_req = {}
            # Only add gpu constraint if job explicitly requests it
            if job.gpus > 0:
                job_req["gpu"] = "true"
            # Merge Explicit constraint_expr
            job_req.update(parse_kv_and(job.constraint_expr))
            placed = None
            for n in nodes:
                # Partition Selector must match
                if not match_partition_selector(n.features, part.node_selector):
                    continue

                # Job Constraints must match
                # Combine node.features with a convenience "gpu_type" 
                # derived from gpu_labels if not present
                node_feats = dict(n.features)
                if "gpu_type" not in node_feats and n.gpu_labels:
                    node_feats["gpu_type"] = n.gpu_labels[0]
                if not match_kv(node_feats, job_req):
                    continue

                # Resource Fit
                if (
                    n.cpus_total - n.cpus_alloc >= job.cpus and
                    n.mem_total_mb - n.mem_alloc_mb >= job.mem_mb and
                    n.gpus_total - n.gpus_alloc >= job.gpus
                ):
                    n.cpus_alloc += job.cpus
                    n.mem_alloc_mb += job.mem_mb
                    n.gpus_alloc += job.gpus
                    job.state = JobState.RUNNING
                    job.started_at = datetime.now(timezone.utc)
                    job.reason = f"Allocated to {n.name}"
                    job.assigned_node = n.name
                    job.launched = False
                    sess.add(job)
                    sess.add(n)
                    placed = n
                    break
            if placed:
                break   #FCFS: Schedule one per tick
        sess.commit()

def scheduler_loop(stop_event: threading.Event):
    """Scheduler Loop"""
    while not stop_event.is_set():
        try:
            scheduler_tick()
        except (ValueError, RuntimeError, ConnectionError) as e:
            print(f"[scheduler] error: {e}")
        except Exception as e:
            print(f"[scheduler] unexpected error: {e}")
            # Re-raise unexpected errors to avoid silent failures
            raise
        time.sleep(LOOP_INTERVAL)

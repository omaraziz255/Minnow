"""
Minnow Controller Routes Nodes
"""
from datetime import datetime, timezone, timedelta
from fastapi import APIRouter, HTTPException, Request
from sqlmodel import select

from src.core.models import Node, NodeState
from src.controller.schemas import NodeHeartBeatIn, NodeOut
from src.core.store import get_session

router = APIRouter(prefix="/api/v1/nodes", tags=["nodes"])

@router.post("/heartbeat", response_model=dict)
def heartbeat(payload: NodeHeartBeatIn):
    """Heartbeat Endpoint"""
    with get_session() as sess:
        node = sess.exec(select(Node).where(Node.name == payload.name)).first()
        now = datetime.now(timezone.utc)
        if node is None:
            node = Node(
                name=payload.name,
                state=NodeState.IDLE,   # The First Valid Heartbeat brings the node up
                cpus_total=payload.cpus_total,
                mem_total_mb=payload.mem_total_mb,
                gpus_total=payload.gpus_total,
                gpu_labels=payload.gpu_labels,
                features=payload.features,
                agent_version=payload.agent_version,
                last_heartbeat_at=now,
            )
            sess.add(node)
        else:
            node.cpus_total = payload.cpus_total
            node.mem_total_mb = payload.mem_total_mb
            node.gpus_total = payload.gpus_total
            node.gpu_labels = payload.gpu_labels
            node.features = payload.features
            node.agent_version = payload.agent_version
            node.last_heartbeat_at = now
            if node.state == NodeState.DOWN:
                node.state = NodeState.IDLE
        sess.commit()
        return {"ok": True, "name": node.name, "state": node.state}

@router.get("")
def list_nodes(request: Request) -> list[NodeOut]:
    """List Nodes Endpoint"""
    with get_session() as sess:
        nodes = sess.exec(select(Node)).all()
        now = datetime.now(timezone.utc)
        timeout = (request.app.state.settings.cluster.heartbeat_timeout_s
        if hasattr(request.app.state, 'settings') else 20)
        out = []
        for n in nodes:
            state = n.state
            if (n.last_heartbeat_at and
            (now - n.last_heartbeat_at.replace(tzinfo=timezone.utc)) > timedelta(seconds=timeout)):
                state = NodeState.DOWN
            out.append(NodeOut(
                name=n.name,
                state=state,
                cpus_total=n.cpus_total,
                cpus_alloc=n.cpus_alloc,
                mem_total_mb=n.mem_total_mb,
                mem_alloc_mb=n.mem_alloc_mb,
                gpus_total=n.gpus_total,
                gpus_alloc=n.gpus_alloc,
                gpu_labels=n.gpu_labels,
                features=n.features,
            ))
        return out

@router.get("/{name}")
def get_node(name: str, request: Request) -> NodeOut:
    """Get Node Endpoint"""
    with get_session() as sess:
        n = sess.exec(select(Node).where(Node.name == name)).first()
        if not n:
            raise HTTPException(status_code=404, detail="Node not found")
        state = n.state
        now = datetime.now(timezone.utc)
        timeout = (request.app.state.settings.cluster.heartbeat_timeout_s
        if hasattr(request.app.state, 'settings') else 20)
        if (n.last_heartbeat_at and
        (now - n.last_heartbeat_at.replace(tzinfo=timezone.utc)) > timedelta(seconds=timeout)):
            state = NodeState.DOWN
        return NodeOut(
            name=n.name,
            state=state,
            cpus_total=n.cpus_total,
            cpus_alloc=n.cpus_alloc,
            mem_total_mb=n.mem_total_mb,
            mem_alloc_mb=n.mem_alloc_mb,
            gpus_total=n.gpus_total,
            gpus_alloc=n.gpus_alloc,
            gpu_labels=n.gpu_labels,
            features=n.features,
        )

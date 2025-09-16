"""
Minnow Controller API Health Check
"""
import threading
from contextlib import asynccontextmanager
from fastapi import FastAPI
from sqlmodel import select
from src.core.store import init_db, get_session
from src.core.models import Partition
from src.controller.routes_nodes import router as nodes_router
from src.controller.routes_jobs import router as jobs_router
from src.controller.routes_agent import router as agent_router
from src.core.config import load_settings
from src.controller.scheduler_loop import scheduler_loop

stop_event = threading.Event()

@asynccontextmanager
async def lifespan(fastapi_app: FastAPI):
    """Lifespan"""
    init_db()
    settings = load_settings()
    fastapi_app.state.settings = settings
    with get_session() as s:
        existing = set(p.name for p in s.exec(select(Partition)).all())
        for pcfg in settings.partitions:
            if pcfg.name not in existing:
                s.add(Partition(
                    name=pcfg.name,
                    node_selector=pcfg.node_selector,
                    qos_default=pcfg.qos_default,
                    priority_weight=pcfg.priority_weight
                ))
        s.commit()
    threading.Thread(target=scheduler_loop, args=(stop_event,), daemon=True).start()
    yield
    # Shutdown logic moved here
    stop_event.set()

app = FastAPI(title="Minnow Controller", version="0.1.0", lifespan=lifespan)

@app.get("/healthz")
def healthz():
    """Health Check Endpoint"""
    return {"status": "ok"}

@app.get("/readyz")
def readyz():
    """Ready Check Endpoint"""
    return {"ready": True if hasattr(app.state, 'settings') else False}


app.include_router(nodes_router)
app.include_router(jobs_router)
app.include_router(agent_router)

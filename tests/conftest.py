"""
Minnow Test Fixtures
"""
import os
import pytest
from fastapi.testclient import TestClient
from sqlmodel import SQLModel
from src.core.store import engine, init_db
from src.core.models import Node, Job, Partition

# Set test database URL before importing the app
os.environ["MINNOW_DATABASE_URL"] = "sqlite:///./test_minnow.db"

from src.controller.api import app  # pylint: disable=all


@pytest.fixture(scope="session", autouse=True)
def setup_test_db():
    """Initialize test database with all required tables"""
    # Create all tables
    init_db()
    yield
    # Cleanup after all tests are done
    # Note: We don't drop tables here to allow inspection of test data if needed


@pytest.fixture(autouse=True)
def clean_db():
    """Clean database between tests to ensure clean state"""
    # Clear all data from tables before each test
    with engine.begin() as conn:
        # Delete in reverse order of dependencies
        conn.execute(SQLModel.metadata.tables[Job.__tablename__].delete())
        conn.execute(SQLModel.metadata.tables[Node.__tablename__].delete())
        conn.execute(SQLModel.metadata.tables[Partition.__tablename__].delete())
    
    # Recreate default partitions after cleaning
    from src.core.config import load_settings
    from src.core.store import get_session
    from sqlmodel import select
    
    settings = load_settings()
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
    
    yield


@pytest.fixture(scope="session")
def client():
    """Client"""
    return TestClient(app)

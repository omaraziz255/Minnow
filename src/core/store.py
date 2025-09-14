"""
Minnow Store
"""
from __future__ import annotations
import os
from typing import Iterator
from contextlib import contextmanager
from sqlmodel import create_engine, SQLModel, Session
import src.core.models  # Import to register models with SQLModel

# Simple dev DB - file in project root
DATABASE_URL = os.environ.get("MINNOW_DATABASE_URL", "sqlite:///./minnow.db")

engine = create_engine(
DATABASE_URL,
echo = True,  # Should be False in production
connect_args={"check_same_thread": False}
if DATABASE_URL.startswith("sqlite://") else {}
)

def init_db() -> None:
    """Initialize the database"""
    # Ensure models are registered
    _ = src.core.models
    SQLModel.metadata.create_all(engine)

@contextmanager
def get_session() -> Iterator[Session]:
    """Get a session"""
    with Session(engine) as session:
        yield session

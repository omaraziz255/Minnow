"""
Minnow Controller Runtime
"""
from collections import defaultdict, deque

# Node Name -> Job IDs to Kill
KILL_QUEUE: dict[str, deque[int]] = defaultdict(deque)

from pathlib import Path
from tempfile import TemporaryDirectory

from lease_queue import LeaseQueue


with TemporaryDirectory() as tmp:
    q = LeaseQueue(Path(tmp) / "queue.db")
    low = q.enqueue("low", priority=1)
    high = q.enqueue("high", priority=9)
    leased_high = q.claim("worker-a", 100, 30)
    assert leased_high.id == high
    assert q.ack(high, "worker-a", leased_high.token)
    assert q.claim("worker-a", 100, 30).id == low
    assert q.counts() == {"ready": 0, "leased": 1, "done": 1, "dead": 0}

print("basic public queue checks passed")

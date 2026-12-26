"""Thread pools dedicated to ASR.

If the synchronous ASR SDK calls shared the event loop's default pool with slow calls
such as intent recognition and memory, they would wait for each other in the same FIFO
queue. Separate pools isolate them. The pools are module-level and shared across event
loops, and threads are created on demand.

Threads blocked on I/O use no CPU, so that pool can be much larger than the core count.
CPU-bound threads are limited by the GIL and oversubscription, so that pool must stay
close to the core count.
"""

import asyncio
import contextvars
import functools
import os
from concurrent.futures import ThreadPoolExecutor

IO_MAX_WORKERS = 64

_CGROUP_V2_MAX = "/sys/fs/cgroup/cpu.max"
_CGROUP_V1_QUOTA = "/sys/fs/cgroup/cpu/cpu.cfs_quota_us"
_CGROUP_V1_PERIOD = "/sys/fs/cgroup/cpu/cpu.cfs_period_us"


def _cgroup_cpu_quota():
    """Container CPU limit (cgroup v2 / v1). Returns None if unlimited or unreadable."""
    try:
        with open(_CGROUP_V2_MAX, encoding="utf8") as f:
            quota, period = f.read().split()
        if quota != "max":
            return max(1, int(quota) // int(period))
    except (OSError, ValueError):
        pass

    try:
        with open(_CGROUP_V1_QUOTA, encoding="utf8") as f:
            quota = int(f.read())
        with open(_CGROUP_V1_PERIOD, encoding="utf8") as f:
            period = int(f.read())
        if quota > 0 and period > 0:
            return max(1, quota // period)
    except (OSError, ValueError):
        pass

    return None


def _affinity_cpu_count():
    """Number of cores available to the process. Returns None if the platform does not
    support it."""
    try:
        return len(os.sched_getaffinity(0))
    except AttributeError:
        return None


def _effective_cpu_count():
    """The strictest of all limits: container limit, affinity, and logical core count."""
    candidates = [c for c in (_cgroup_cpu_quota(), _affinity_cpu_count(), os.cpu_count()) if c]
    return max(1, min(candidates or [1]))


CPU_MAX_WORKERS = max(1, _effective_cpu_count() * 2 // 3)

_io_pool = ThreadPoolExecutor(max_workers=IO_MAX_WORKERS, thread_name_prefix="asr-io")
_cpu_pool = ThreadPoolExecutor(max_workers=CPU_MAX_WORKERS, thread_name_prefix="asr-cpu")


async def _run(pool, func, *args, **kwargs):
    loop = asyncio.get_running_loop()
    ctx = contextvars.copy_context()
    return await loop.run_in_executor(
        pool, functools.partial(ctx.run, func, *args, **kwargs)
    )


async def run_in_io_pool(func, *args, **kwargs):
    """I/O-bound blocking, such as cloud ASR requests and writing audio to disk."""
    return await _run(_io_pool, func, *args, **kwargs)


async def run_in_cpu_pool(func, *args, **kwargs):
    """CPU-bound blocking, such as local ASR decoding."""
    return await _run(_cpu_pool, func, *args, **kwargs)

import queue
import threading


class ReportQueue(queue.Queue):
    """Per-connection history backlog; never block speech on a slow reporter."""

    def __init__(self, capacity=64):
        try:
            size = int(capacity)
        except (TypeError, ValueError, OverflowError):
            size = 64
        super().__init__(maxsize=size if size > 0 else 64)
        self.dropped = 0
        self._offer_lock = threading.Lock()

    def offer(self, item, logger, context=""):
        """Add to the queue. If it is full, drop the oldest record and keep the newest."""
        count = 0
        with self._offer_lock:
            try:
                self.put_nowait(item)
                return
            except queue.Full:
                pass
            # A consumer may empty the queue at the same time while making room
            try:
                self.get_nowait()
                self.task_done()
                self.dropped += 1
                count = self.dropped
            except queue.Empty:
                pass
            self.put_nowait(item)  # put always succeeds while the lock is held
        if count and (count == 1 or count % 100 == 0):
            msg = f"Reporting queue is full, dropped the oldest record to make room, capacity={self.maxsize}, dropped so far={count}"
            if context:
                msg += f", device={context}"
            logger.warning(msg)

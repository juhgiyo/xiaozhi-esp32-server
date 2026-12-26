import queue
import unittest
from concurrent.futures import ThreadPoolExecutor
from unittest.mock import Mock

from core.utils.report_queue import ReportQueue


class ReportQueueTests(unittest.TestCase):
    def test_overflow_drops_oldest_keeps_newest(self):
        backlog = ReportQueue("2")
        logger = Mock()
        backlog.offer("first", logger)
        backlog.offer("second", logger)
        backlog.offer("third", logger, context="device_1")  # Pushes out first
        self.assertEqual(backlog.dropped, 1)
        self.assertNotIn("third", str(logger.warning.call_args))  # Does not leak the content of the record
        self.assertIn("device_1", str(logger.warning.call_args))
        self.assertEqual(backlog.get_nowait(), "second")
        backlog.task_done()
        self.assertEqual(backlog.get_nowait(), "third")
        backlog.task_done()
        self.assertEqual(backlog.unfinished_tasks, 0)
        # Normal queueing resumes once there is room
        backlog.offer("fourth", logger)
        self.assertEqual(backlog.get_nowait(), "fourth")
        backlog.task_done()

    def test_consumer_drains_between_full_and_evict(self):
        """offer does not raise when a consumer empties the queue concurrently"""
        backlog = ReportQueue(1)
        logger = Mock()
        backlog.offer("old", logger)
        orig_put = backlog.put_nowait
        stolen = False

        def racy_put(item):
            nonlocal stolen
            if not stolen:
                stolen = True
                backlog.get_nowait()  # Simulates a consumer taking the data concurrently
                backlog.task_done()
                raise queue.Full
            return orig_put(item)

        backlog.put_nowait = racy_put
        backlog.offer("new", logger)
        self.assertEqual(backlog.get_nowait(), "new")
        backlog.task_done()
        self.assertEqual(backlog.unfinished_tasks, 0)
        self.assertEqual(backlog.dropped, 0)  # No record was really dropped

    def test_concurrent_producers_without_consumer(self):
        backlog = ReportQueue(8)
        logger = Mock()
        with ThreadPoolExecutor(max_workers=5) as pool:
            list(pool.map(lambda i: backlog.offer(i, logger), range(1008)))
        self.assertEqual(backlog.qsize(), 8)
        self.assertEqual(backlog.unfinished_tasks, 8)
        self.assertEqual(backlog.dropped, 1000)
        self.assertEqual(logger.warning.call_count, 11)
        # The order of getting the lock is not fixed, so only check the number kept and
        # that there are no duplicates
        retained = [backlog.get_nowait() for _ in range(8)]
        self.assertEqual(len(set(retained)), 8)
        self.assertTrue(all(0 <= i < 1008 for i in retained))

    def test_invalid_size_never_means_unbounded(self):
        for value in (0, -1, None, "invalid", float("inf")):
            self.assertEqual(ReportQueue(value).maxsize, 64)

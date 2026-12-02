"""New macOS reference suite for the published task queue specification."""
import inspect
import unittest

from solution import TaskQueue


class TaskQueueTests(unittest.TestCase):
    def setUp(self):
        self.queue = TaskQueue()
        self.events = []

    def add(self, name, priority):
        self.queue.add(name, priority, lambda: self.events.append(name))

    def test_empty(self):
        self.assertIsNone(self.queue.run_next())

    def test_priority(self):
        self.add("first", -2)
        self.add("second", 9)
        self.queue.run_next()
        self.assertEqual(self.events, ["second"])

    def test_fifo(self):
        self.add("z", 1)
        self.add("a", 1)
        self.queue.run_next()
        self.queue.run_next()
        self.assertEqual(self.events, ["z", "a"])

    def test_duplicate(self):
        self.add("same", 1)
        self.assertFalse(self.queue.add("same", 100, lambda: self.events.append("duplicate")))
        self.queue.run_next()
        self.queue.run_next()
        self.assertEqual(self.events, ["same"])

    def test_retry_limit(self):
        def fail():
            self.events.append("attempt")
            raise RuntimeError()

        self.queue.add("work", 1, fail)
        for _ in range(7):
            self.assertIsNone(self.queue.run_next())
        self.assertEqual(len(self.events), 4)

    def test_retry_can_succeed(self):
        def callback():
            self.events.append("attempt")
            if len(self.events) == 1:
                raise RuntimeError()

        self.queue.add("work", 1, callback)
        self.queue.run_next()
        self.queue.run_next()
        self.queue.run_next()
        self.assertEqual(len(self.events), 2)

    def test_completed_not_repeated(self):
        self.add("done", 1)
        self.queue.run_next()
        self.queue.run_next()
        self.assertEqual(self.events, ["done"])

    def test_signatures(self):
        for method, parameters in (("__init__", ["self"]), ("add", ["self", "task_id", "priority", "callback"]),
                                   ("run_next", ["self"])):
            self.assertEqual(list(inspect.signature(getattr(TaskQueue, method)).parameters), parameters)

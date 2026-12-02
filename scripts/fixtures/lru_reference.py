"""Independent checks for a cache exposing a conventional get and mutator API."""
from concurrent.futures import ThreadPoolExecutor
from threading import RLock
import unittest

from candidate import Cache, put


class CacheTests(unittest.TestCase):
    def setUp(self):
        self.cache = Cache(2)

    def test_reads_refresh_recency(self):
        put(self.cache, "a", 1)
        put(self.cache, "b", 2)
        self.assertEqual(self.cache.get("a"), 1)
        put(self.cache, "c", 3)
        self.assertEqual(self.cache.get("a"), 1)
        self.assertEqual(self.cache.get("c"), 3)
        try:
            self.assertNotEqual(self.cache.get("b"), 2)
        except KeyError:
            pass

    def test_update_changes_value_and_recency(self):
        put(self.cache, "a", 1)
        put(self.cache, "b", 2)
        put(self.cache, "a", 4)
        put(self.cache, "c", 3)
        self.assertEqual(self.cache.get("a"), 4)
        try:
            self.assertNotEqual(self.cache.get("b"), 2)
        except KeyError:
            pass

    def test_threaded_access(self):
        def work(index):
            put(self.cache, "shared", index)
            return self.cache.get("shared")

        with ThreadPoolExecutor(max_workers=8) as pool:
            self.assertTrue(all(isinstance(value, int) for value in pool.map(work, range(256))))

    def test_ordered_dictionary_and_reentrant_lock_instances(self):
        from collections import OrderedDict

        members = vars(self.cache).values()
        self.assertTrue(any(isinstance(value, OrderedDict) for value in members))
        self.assertTrue(any(isinstance(value, type(RLock())) for value in members))

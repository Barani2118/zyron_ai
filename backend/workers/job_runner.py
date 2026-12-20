"""Runs scans in the background so the web page never freezes."""
import logging
from concurrent.futures import ThreadPoolExecutor

log = logging.getLogger("zyron.jobs")


class JobRunner:
    def __init__(self):
        self.sync = False
        self._pool = None

    def init(self, workers=2, sync=False):
        self.sync = sync
        self._pool = None if sync else ThreadPoolExecutor(max_workers=max(1, workers), thread_name_prefix="zyron-job")

    def submit(self, fn, *args):
        if self.sync or self._pool is None:
            fn(*args)
            return None
        future = self._pool.submit(fn, *args)
        future.add_done_callback(lambda f: f.exception() and log.error("Job crashed: %r", f.exception()))
        return future

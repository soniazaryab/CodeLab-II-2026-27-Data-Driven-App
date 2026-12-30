"""
background.py
-------------
Runs slow API calls on a worker thread so the window never freezes.

Tkinter is NOT thread-safe: widgets may only be touched from the main
thread. So the worker thread only does the network call and puts the
result in a queue. The main thread checks that queue every 50 ms using
root.after() and then runs the success / error callback itself.
"""

import queue
import threading
import time

POLL_INTERVAL_MS = 50
TIME_BUDGET = 0.025          # seconds of GUI work per turn


class BackgroundTaskRunner:
    """Run functions in the background and deliver results to the GUI."""

    def __init__(self, root):
        self.root = root
        self._results = queue.Queue()
        self._polling = False

    def run(self, task, on_success, on_error=None):
        """Call task() on a worker thread.

        on_success(result) or on_error(exception) is later called on the
        main (GUI) thread, so it is safe for them to update widgets.
        """
        def worker():
            try:
                result = task()
            except Exception as error:   # noqa: BLE001 - passed to on_error
                self._results.put((on_error, error))
            else:
                self._results.put((on_success, result))

        threading.Thread(target=worker, daemon=True).start()
        if not self._polling:
            self._polling = True
            self.root.after(POLL_INTERVAL_MS, self._check_results)

    def _check_results(self):
        """Deliver finished results, then keep polling.

        At most TIME_BUDGET seconds are spent per turn: if many flags arrive
        at once they are handed over a few at a time, so the window can still
        redraw and react to the mouse in between (no freezing)."""
        started = time.perf_counter()
        while time.perf_counter() - started < TIME_BUDGET:
            try:
                callback, value = self._results.get_nowait()
            except queue.Empty:
                self.root.after(POLL_INTERVAL_MS, self._check_results)
                return
            if callback is not None:
                callback(value)
        self.root.after(1, self._check_results)      # more waiting: continue almost at once

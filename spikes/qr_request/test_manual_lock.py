"""Check the existing manual admin route's lock boundary for QR design reuse."""

from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from threading import Event, RLock
from types import SimpleNamespace
import unittest

import admin


class ManualRouteLockTests(unittest.TestCase):
    def test_concurrent_manual_grant_creations_serialize_before_helper(self):
        page_lock = RLock()
        mode_lock = RLock()
        first_entered = Event()
        release_first = Event()
        second_started = Event()
        second_entered = Event()

        @contextmanager
        def page_action_lock(page_id):
            self.assertEqual(page_id, "guest")
            with page_lock:
                yield

        @contextmanager
        def locked():
            with mode_lock:
                yield

        runtime = SimpleNamespace(
            page_action_lock=page_action_lock,
            GUEST_ACCESS=SimpleNamespace(locked=locked),
        )

        def request(number):
            def create(_page_id, _payload):
                if number == 1:
                    first_entered.set()
                    self.assertTrue(release_first.wait(3))
                else:
                    second_entered.set()

            handler = SimpleNamespace(_require_admin=lambda: True,
                                      _create_qurl=create)
            if number == 2:
                second_started.set()
            admin.handle_post(handler, "/api/admin/pages/guest/qurls", {}, runtime)

        with ThreadPoolExecutor(max_workers=2) as pool:
            first = pool.submit(request, 1)
            self.assertTrue(first_entered.wait(3))
            second = pool.submit(request, 2)
            self.assertTrue(second_started.wait(3))
            self.assertFalse(second_entered.wait(0.05))
            release_first.set()
            first.result(timeout=3)
            second.result(timeout=3)
        self.assertTrue(second_entered.is_set())


if __name__ == "__main__":
    unittest.main()

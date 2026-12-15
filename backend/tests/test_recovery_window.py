from threading import Thread
import unittest
from unittest.mock import patch

from backend.mcp.circuit_breaker import BreakerConfig, CircuitBreaker


class RecoveryWindow(unittest.TestCase):
    def test_nonempty_snapshot_does_not_deadlock(self):
        registry = CircuitBreaker()
        registry.record_success("a")
        result = {}
        thread = Thread(target=lambda: result.update(registry.get_all_statuses()), daemon=True)
        thread.start()
        thread.join(timeout=2)
        self.assertFalse(thread.is_alive())
        self.assertEqual(result["a"]["total_successes"], 1)

    def test_transition_consumes_a_probe_slot(self):
        for cap in (1, 2):
            registry = CircuitBreaker()
            registry.configure("a", BreakerConfig(failure_threshold=1, half_open_max_requests=cap))
            with patch("time.time", return_value=1000):
                registry.record_failure("a")
                self.assertFalse(registry.allow_request("a"))
            with patch("time.time", return_value=1300):
                self.assertEqual([registry.allow_request("a") for _ in range(cap+1)],
                                 [True] * cap + [False])
                registry.record_success("a")
                self.assertTrue(registry.allow_request("a"))

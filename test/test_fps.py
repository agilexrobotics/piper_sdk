import unittest
from unittest.mock import patch

from piper_sdk.utils.fps import C_FPSCounter


class TestRealtimeFPS(unittest.TestCase):
    @patch("piper_sdk.utils.fps.time")
    def test_short_query_preserves_history_for_longer_windows(self, clock):
        counter = C_FPSCounter(start_realtime_fps=True)
        counter.add_variable("camera", window_size=3)
        for stamp in (0.0, 0.25, 0.5, 0.75):
            clock.perf_counter.return_value = stamp
            counter.increment("camera")

        clock.perf_counter.return_value = 1.0
        self.assertEqual(counter.get_real_time_fps("camera"), 3.0)
        self.assertEqual(counter.get_real_time_fps("camera", window=0.25), 4.0)
        self.assertEqual(counter.get_real_time_fps("camera"), 3.0)

        clock.perf_counter.return_value = 1.5
        self.assertEqual(counter.get_real_time_fps("camera", window=0.25), 0.0)
        self.assertEqual(counter.get_real_time_fps("camera"), 2.0)

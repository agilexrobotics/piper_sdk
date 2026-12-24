import math
import unittest

from piper_sdk.utils.validator import Validator


class JointLimitTest(unittest.TestCase):
    def test_nan_bound_does_not_disable_clamping(self):
        for limits in ([math.nan, 1.0], [-1.0, math.nan], [math.nan, math.nan]):
            with self.subTest(limits=limits), self.assertRaises(ValueError):
                Validator.clamp_joints([0.0, 2.0], 2, [[-1.0, 1.0], limits])

    def test_ordered_and_equal_limits(self):
        Validator.validate_min_max(-1, 1)
        Validator.validate_min_max(0, 0)
        self.assertEqual(Validator.clamp_joints([0.0], 1, [[0, 0]]), [0.0])
        with self.assertRaises(ValueError):
            Validator.validate_min_max(1, -1)

import math
import unittest

from piper_sdk.utils.tf import euler_convert_quat, normalize_quat, quat_convert_euler


class QuaternionScaleTest(unittest.TestCase):
    def test_orientation_is_independent_of_scale(self):
        angles = (0.25, -0.5, 0.75)
        quat = euler_convert_quat(*angles)
        for scale in (1.0, -1.0, 1e-200, 1e200):
            with self.subTest(scale=scale):
                actual = quat_convert_euler(*(scale * value for value in quat))
                for angle, expected in zip(actual, angles):
                    self.assertAlmostEqual(angle, expected)

    def test_zero_and_nonfinite_quaternions_are_invalid(self):
        for component in (0.0, math.nan, math.inf, -math.inf):
            with self.subTest(component=component), self.assertRaises(ValueError):
                quat_convert_euler(0.0, component, 0.0, 0.0)

    def test_normalize_large_components(self):
        self.assertEqual(normalize_quat(1e308, -1e308, 1e308, 1e308), (0.5, -0.5, 0.5, 0.5))

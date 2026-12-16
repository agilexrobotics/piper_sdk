import struct
import unittest
# python3 -m unittest discover -s test -p 'test_*.py'
import can

from piper_sdk.interface.piper_interface import C_PiperInterface
from piper_sdk.interface.piper_interface_v2 import C_PiperInterface_V2
from piper_sdk.interface.piper_interface_v3 import C_PiperInterface_V3


def _frame(arbitration_id, data, timestamp=123.0):
    msg = can.Message(arbitration_id=arbitration_id, data=data, is_extended_id=False)
    msg.timestamp = timestamp
    return msg


def _limit_speed_frame(motor_num, max_angle, min_angle, max_spd, timestamp=100.0):
    data = struct.pack(">BhhHB", motor_num, max_angle, min_angle, max_spd, 0)
    return _frame(0x473, data, timestamp=timestamp)


def _acc_limit_frame(motor_num, max_acc, timestamp=200.0):
    data = struct.pack(">BH5B", motor_num, max_acc, 0, 0, 0, 0, 0)
    return _frame(0x47C, data, timestamp=timestamp)


def _resp_instruction_frame(instruction_index, is_set_zero_successfully, timestamp=300.0):
    data = [instruction_index, is_set_zero_successfully] + [0] * 6
    return _frame(0x476, data, timestamp=timestamp)


class InterfaceStateRegressionTests(unittest.TestCase):
    INTERFACE_CLASSES = (
        ("v1", C_PiperInterface),
        ("v2", C_PiperInterface_V2),
        ("v3", C_PiperInterface_V3),
    )

    def test_all_motor_angle_limit_max_spd_slots_do_not_alias_and_update_motor2_timestamp(self):
        expected = {
            1: (1500, -1500, 300, 101.0),
            2: (1800, 0, 250, 102.0),
            3: (0, -1700, 280, 103.0),
            4: (1000, -1000, 290, 104.0),
            5: (750, -750, 260, 105.0),
            6: (1200, -1200, 300, 106.0),
        }

        for label, cls in self.INTERFACE_CLASSES:
            with self.subTest(interface=label):
                # Send motor 2 alone first to verify its timestamp is not dropped.
                single = cls(f"test-m2-ts-{label}", can_auto_init=False)
                single.ParseCANFrame(_limit_speed_frame(2, 1800, 0, 250, timestamp=55.5))
                single_all = single.GetAllMotorAngleLimitMaxSpd()
                self.assertEqual(single_all.time_stamp, 55.5)
                self.assertEqual(single_all.all_motor_angle_limit_max_spd.motor[2].motor_num, 2)

                iface = cls(f"test-all-limit-{label}", can_auto_init=False)
                for motor_num, (max_a, min_a, max_spd, ts) in expected.items():
                    iface.ParseCANFrame(_limit_speed_frame(motor_num, max_a, min_a, max_spd, timestamp=ts))

                snapshot = iface.GetAllMotorAngleLimitMaxSpd()
                self.assertEqual(snapshot.time_stamp, 106.0)
                motors = snapshot.all_motor_angle_limit_max_spd.motor
                seen_ids = set()
                for motor_num, (max_a, min_a, max_spd, _) in expected.items():
                    entry = motors[motor_num]
                    self.assertNotIn(id(entry), seen_ids)
                    seen_ids.add(id(entry))
                    self.assertEqual(entry.motor_num, motor_num)
                    self.assertEqual(entry.max_angle_limit, max_a)
                    self.assertEqual(entry.min_angle_limit, min_a)
                    self.assertEqual(entry.max_joint_spd, max_spd)

    def test_all_motor_max_acc_limit_slots_do_not_alias(self):
        expected = {
            1: (400, 201.0),
            2: (420, 202.0),
            3: (440, 203.0),
            4: (460, 204.0),
            5: (480, 205.0),
            6: (500, 206.0),
        }

        for label, cls in self.INTERFACE_CLASSES:
            with self.subTest(interface=label):
                iface = cls(f"test-all-acc-{label}", can_auto_init=False)
                for motor_num, (max_acc, ts) in expected.items():
                    iface.ParseCANFrame(_acc_limit_frame(motor_num, max_acc, timestamp=ts))

                snapshot = iface.GetAllMotorMaxAccLimit()
                self.assertEqual(snapshot.time_stamp, 206.0)
                motors = snapshot.all_motor_max_acc_limit.motor
                seen_ids = set()
                for motor_num, (max_acc, _) in expected.items():
                    entry = motors[motor_num]
                    self.assertNotIn(id(entry), seen_ids)
                    seen_ids.add(id(entry))
                    self.assertEqual(entry.joint_motor_num, motor_num)
                    self.assertEqual(entry.max_joint_acc, max_acc)

    def test_clear_resp_set_instruction_resets_fields(self):
        for label, cls in self.INTERFACE_CLASSES:
            with self.subTest(interface=label):
                iface = cls(f"test-clear-resp-{label}", can_auto_init=False)
                iface.ParseCANFrame(_resp_instruction_frame(0x75, 0x01, timestamp=321.5))

                resp = iface.GetRespInstruction()
                self.assertEqual(resp.time_stamp, 321.5)
                self.assertEqual(resp.instruction_response.instruction_index, 0x75)
                self.assertEqual(resp.instruction_response.is_set_zero_successfully, 0x01)

                iface.ClearRespSetInstruction()
                cleared = iface.GetRespInstruction()
                self.assertEqual(cleared.time_stamp, 0)
                self.assertEqual(cleared.instruction_response.instruction_index, -1)
                self.assertEqual(cleared.instruction_response.is_set_zero_successfully, -1)


if __name__ == "__main__":
    unittest.main()

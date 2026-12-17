#!/usr/bin/env python3
# -*-coding:utf8-*-
import time
from piper_sdk import *

# 测试代码
if __name__ == "__main__":
    piper = C_PiperInterface_V3(can_name="can0", dh_is_offset=1)
    piper.ConnectPort()
    # 使用前需要使能
    piper.EnableFkCal()
    # 注意，由于计算在单一线程中十分耗费资源，打开后会导致cpu占用率上升接近一倍
    while True:
        # 反馈 6x6 浮点数列表，表示 1-6 号关节相对 base_link 的位姿（单位 mm、度），-1 表示 joint6 的位姿
        print(f"feedback:{piper.GetFK('feedback')[-1]}")
        print(f"control:{piper.GetFK('control')}")
        time.sleep(0.01)

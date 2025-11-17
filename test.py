import pyrealsense2 as rs

# 列出所有设备
context = rs.context()
devices = context.query_devices()
print(f"Found {len(devices)} devices")

for dev in devices:
    print(f"Device: {dev.get_info(rs.camera_info.name)}")

exit(0)

'''
from Robotic_Arm.rm_robot_interface import *
robot = RoboticArm(rm_thread_mode_e.RM_TRIPLE_MODE_E)
handle = robot.rm_create_robot_arm("192.168.4.48", 8080)
print("机械臂ID：", handle.id)

software_info = robot.rm_get_arm_software_info()
if software_info[0] == 0:
    print("\n================== Arm Software Information ==================")
    print("Arm Model: ", software_info[1]['product_version'])
    print("Algorithm Library Version: ", software_info[1]['algorithm_info']['version'])
    print("Control Layer Software Version: ", software_info[1]['ctrl_info']['version'])
    print("Dynamics Version: ", software_info[1]['dynamic_info']['model_version'])
    print("Planning Layer Software Version: ", software_info[1]['plan_info']['version'])
    print("==============================================================\n")
else:
    print("\nFailed to get arm software information, Error code: ", software_info[0], "\n")
exit(0)
'''

from config import cfgs
# import torch
# print(f"torch.__version__: {torch.__version__}")
# print(f"CUDA available: {torch.cuda.is_available()}")
# print(f"cudnn version: {torch.backends.cudnn.version()}")
# print(f"Number of CUDA devices: {torch.cuda.device_count()}")

from GraspnetBaseline.myGraspDemo import MyGraspnet

my_graspnet = MyGraspnet()
my_graspnet.get_predict()

# print('graspDemo module imported successfully')
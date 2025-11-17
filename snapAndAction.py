from VisualModule.getCameraCalibratedModel import create_point_cloud_from_rgbd as gcp
from MotionController.MotionController import MotionController
from VisualModule.objectDetector import ObjectDetector
import numpy as np

if __name__ == "__main__" :
    
    pass_pose = np.array([144.291, -333.423, 3.016, -0.318, -0.256, 0.700])
    pass_joint = np.array([-69.487, -63.209, -74.808, 123.785, 88.961, -0.369])
    object_detector = ObjectDetector()
    pose_controller = MotionController()
    while True :
        choice = input("请选择：1. 抓取物品 2. 放置物品 3. 退出程序：")

        target_pose = object_detector.get_targets(["cup", "bottle"])

        for i in range(len(target_pose)) :
            print(f"i: {i}, target_pose[i]: {target_pose[i]}")
        pose_choice = int(input(f"请选择目标位置 (0-{len(target_pose)-1}): "))
        if pose_choice < 0 or pose_choice >= len(target_pose) :
            print("选择错误")
        else: 
            pose = target_pose[pose_choice].tolist() + [0, 1.57, 0]
        print(f"已选择 pose: {pose}")

        if choice == "1":
            pose_controller.move_pose(pass_pose, type="movej_p")
            pose_controller.move_pose(pose, type="movel")
        elif choice == "2":
            pose_controller.move_pose(pose)
        elif choice == "3":
            object_detector.stop()
            break
        else:
            print("无效选择")

    """################ 获取Z坐标最小的点 #################
    print("获取点云...")
    points = gcp()
    print("获取成功!")
    points = np.asarray(points.points)  # 形状为 (N, 3)
    min_z_point = None
    if len(points) == 0:
        print("点云为空！")
    else:
        min_z_idx = np.argmin(points[:, 2])  # 第2列是Z轴, 找到 Z 坐标最小的点的索引
        
        min_z_point = points[min_z_idx] #  获取该点的XYZ坐标
        print("Z坐标最小的点:", min_z_point)  # 输出 [x, y, z]
    target_pose = (min_z_point*1000).tolist() + [0, 0, 0]
    """
    

    # pose_controller.move_to_pose(target_pose)

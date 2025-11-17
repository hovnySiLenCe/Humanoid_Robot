# distance_center
import pyrealsense2 as rs
import numpy as np
import cv2
import os
 
# 初始化深度相机
pipeline = rs.pipeline()
config = rs.config()
config.enable_stream(rs.stream.depth, 640, 480, rs.format.z16, 30)
config.enable_stream(rs.stream.color, 640, 480, rs.format.bgr8, 30)
 
pipeline.start(config)
 
try:
    frames = pipeline.wait_for_frames(timeout_ms=10000)
    depth_frame = frames.get_depth_frame()
    color_frame = frames.get_color_frame()
    
    save_path = "GraspData"
    cv2.imwrite(os.path.join(save_path, "depth-1.png"), np.asanyarray(depth_frame.get_data()))
    cv2.imwrite(os.path.join(save_path, "color-1.png"), np.asanyarray(color_frame.get_data()))


    while True:
        try:
            # 等待深度数据帧和RGB数据帧，设置等待时间为10秒
            frames = pipeline.wait_for_frames(timeout_ms=10000)
            depth_frame = frames.get_depth_frame()
            color_frame = frames.get_color_frame()

 
            if not depth_frame or not color_frame:
                continue
 
            # 获取深度图像的原始数据
            depth_data = np.asanyarray(depth_frame.get_data())
 
            # 获取RGB图像的原始数据
            color_data = np.asanyarray(color_frame.get_data())
 
            # 在深度图像上叠加距离信息
            depth_value = depth_frame.get_distance(320, 240)  # 320, 240是图像中心像素坐标
            distance_in_meters = round(depth_value, 2)
            cv2.putText(color_data, f"Distance: {distance_in_meters} m", (10, 30),
                        cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 0, 255), 2)
 
            # 在图像中心上点上加上标记
            center_x, center_y = 320, 240  # 图像中心像素坐标
            cv2.drawMarker(color_data, (center_x, center_y), (0, 255, 0), cv2.MARKER_CROSS, markerSize=20, thickness=2)
 
            # 使用伪彩色映射器将深度数据转换为伪彩色图像
            colorizer = rs.colorizer()
            depth_colormap = np.asanyarray(colorizer.colorize(depth_frame).get_data())
 
            # 创建一个窗口，显示彩色图像和伪彩色深度图像
            combined_image = np.hstack((color_data, depth_colormap))
            cv2.imshow("Combined Image", combined_image)
 
            # 按Esc键退出循环
            key = cv2.waitKey(1)
            if key == 27:
                break
        except RuntimeError as e:
            print(f"等待帧时发生错误: {e}")
 
finally:
    pipeline.stop()
    cv2.destroyAllWindows()
import pyrealsense2 as rs
import numpy as np
import cv2
import os
import time
 
def get_color_images(left_save_dir, right_save_dir):
    # 创建左目和右目的保存路径
    if not os.path.exists(left_save_dir):
        os.makedirs(left_save_dir)
    if not os.path.exists(right_save_dir):
        os.makedirs(right_save_dir)
 
    # 配置和启动Realsense流
    pipeline = rs.pipeline()
    config = rs.config()
    config.enable_stream(rs.stream.color, 640, 480, rs.format.bgr8, 30)  # 配置彩色流
    pipeline.start(config)
 
    try:
        while True:
            # 获取图像
            frames = pipeline.wait_for_frames()
            color_frame = frames.get_color_frame()
 
            # 将图像数据转换为OpenCV格式
            color_image = None
            if color_frame:
                color_image = np.asanyarray(color_frame.get_data())
 
                # 获取当前时间戳
                t = time.time()
                tname = str(t)[5:10]  # 提取时间的秒数作为时间戳的名称
 
                # 保存图像到左目和右目的不同文件夹，使用不同的文件名
                left_image_name = 'left_color_image' + str(tname) + '.png'
                right_image_name = 'right_color_image' + str(tname) + '.png'
 
                cv2.imwrite(os.path.join(left_save_dir, left_image_name), color_image)  # 保存左目彩色图像
                cv2.imwrite(os.path.join(right_save_dir, right_image_name), color_image)  # 保存右目彩色图像
 
                # 实时显示彩色图像
                cv2.imshow('RealSense Color Image', color_image)
 
            # 等待1毫秒并检查是否按下Esc键
            key = cv2.waitKey(1)
            if key == 27:  # 27是Esc键的ASCII码
                break
 
    finally:
        # 停止数据流并销毁窗口
        pipeline.stop()
        cv2.destroyAllWindows()
 
if __name__ == "__main__":
    left_save_dir = r"left_folder_path"  # 保存左目彩色图像的文件夹路径
    right_save_dir = r"right_folder_path"  # 保存右目彩色图像的文件夹路径
 
    get_color_images(left_save_dir, right_save_dir)  # 获取并保存彩色图像
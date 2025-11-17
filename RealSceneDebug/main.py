import pyrealsense2 as rs  # 导入Intel RealSense库，用于处理深度摄像头数据
import numpy as np  # 导入NumPy库，用于数组操作
import cv2  # 导入OpenCV库，用于图像处理
from ultralytics import YOLO  # 导入YOLO库，用于目标检测
import threading  # 导入线程库，用于多线程处理

# 定义目标检测函数
def detect_objects(model, color_image, depth_frame):
    results = model(color_image)  # 使用YOLO模型对彩色图像进行目标检测

    # 遍历检测结果中的每个目标
    for result in results[0].boxes:
        box = result.xyxy[0].cpu().numpy().astype(int)  # 获取目标的边界框坐标
        confidence = float(result.conf.cpu().numpy().item())  # 获取目标的置信度
        class_id = int(result.cls.cpu().numpy().item())  # 获取目标的类别ID
        label = model.names[class_id]  # 根据类别ID获取类别名称

        if confidence > 0.5:  # 如果置信度大于0.5，认为检测有效
            startX, startY, endX, endY = box  # 提取边界框的起始和结束坐标
            centerX, centerY = (startX + endX) // 2, (startY + endY) // 2  # 计算边界框中心点
            depth = depth_frame.get_distance(centerX, centerY)  # 获取中心点的深度值

            # 在彩色图像上绘制边界框
            cv2.rectangle(color_image, (startX, startY), (endX, endY), (0, 255, 0), 2)
            # 在边界框上方显示目标标签、置信度和深度信息
            text = f"{label} ({confidence:.2f}), Depth: {depth:.2f}m" if depth > 0 else f"{label} ({confidence:.2f}), Depth: N/A"
            cv2.putText(color_image, text, (startX, startY - 10), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 0), 2)

# 定义主函数，用于目标检测和深度显示
def detect_objects_and_display_depth():
    pipeline = rs.pipeline()  # 创建RealSense管道对象
    config = rs.config()  # 创建配置对象
    # 配置彩色和深度流
    config.enable_stream(rs.stream.color, 640, 480, rs.format.bgr8, 30)
    config.enable_stream(rs.stream.depth, 640, 480, rs.format.z16, 30)
    pipeline.start(config)  # 启动管道

    align = rs.align(rs.stream.color)  # 创建对齐对象，用于对齐深度和彩色图像
    model = YOLO("yolov8m.pt")  # 加载YOLO模型

    frame_count = 0  # 初始化帧计数器
    detection_interval = 5  # 每5帧进行一次目标检测

    try:
        while True:
            frames = pipeline.wait_for_frames()  # 获取一组帧（彩色和深度）
            aligned_frames = align.process(frames)  # 对齐帧
            color_frame = aligned_frames.get_color_frame()  # 获取彩色帧
            depth_frame = aligned_frames.get_depth_frame()  # 获取深度帧

            if not color_frame or not depth_frame:  # 如果帧无效，跳过本次循环
                continue

            # 将帧数据转换为NumPy数组
            color_image = np.asanyarray(color_frame.get_data())
            depth_image = np.asanyarray(depth_frame.get_data())
            # 将深度图像转换为伪彩色图像
            depth_colormap = cv2.applyColorMap(cv2.convertScaleAbs(depth_image, alpha=0.03), cv2.COLORMAP_JET)

            if frame_count % detection_interval == 0:  # 每隔指定帧数进行一次检测
                # 在单独的线程中运行目标检测
                detection_thread = threading.Thread(target=detect_objects, args=(model, color_image, depth_frame))
                detection_thread.start()

            # 显示彩色图像和深度伪彩色图像
            cv2.imshow('RealSense Color Image', color_image)
            cv2.imshow('RealSense Depth Colormap', depth_colormap)

            key = cv2.waitKey(1)  # 等待键盘输入
            if key == 27:  # 如果按下ESC键，退出循环
                break

            frame_count += 1  # 增加帧计数器

    finally:
        pipeline.stop()  # 停止管道
        cv2.destroyAllWindows()  # 关闭所有OpenCV窗口

# 如果当前脚本是主程序，运行主函数
if __name__ == "__main__":
    detect_objects_and_display_depth()
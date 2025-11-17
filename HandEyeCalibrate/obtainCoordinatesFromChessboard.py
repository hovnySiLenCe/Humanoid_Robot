import cv2
import pyrealsense2 as rs
import numpy as np
import os

pipeline = rs.pipeline()
config = rs.config()
config.enable_stream(rs.stream.color, 640, 480, rs.format.bgr8, 30)
config.enable_stream(rs.stream.depth, 640, 480, rs.format.z16, 30)
pipeline.start(config)
save_path = "GraspData"


# 设置棋盘格的尺寸
chessboard_size = (8, 5)  # 内角点数，8列5行
square_size = 0.03  # 每个方格的边长，单位为米

# 导入相机内参和畸变参数
# 焦距 fx, fy, 光心 cx, cy
# 畸变系数 k1, k2 
fx, fy, cx, cy = 602.631103515625, 601.4833984375, 323.832275390625, 244.25454711914062
k1, k2 = 0, 0
K = np.array([[fx, 0, cx], 
              [0, fy, cy], 
              [0, 0, 1]], dtype=np.float64)   # K为相机内参矩阵
dist_coeffs = np.array([k1, k2, 0, 0], dtype=np.float64)   # 畸变系数

# 创建棋盘格的世界坐标系点
objp = np.zeros((chessboard_size[0] * chessboard_size[1], 3), np.float32)
objp[:, :2] = np.mgrid[0:chessboard_size[0], 0:chessboard_size[1]].T.reshape(-1, 2)
objp *= square_size

while True:
    frames = pipeline.wait_for_frames()

    # 获取深度和彩色图对齐器
    align = rs.align(rs.stream.color)
    aligned_frames = align.process(frames)

    color_frame = aligned_frames.get_color_frame()
    depth_frame = aligned_frames.get_depth_frame()

    cv2.imshow('Color Frame', np.asanyarray(color_frame.get_data()))

    colorizer = rs.colorizer()
    depth_colormap = np.asanyarray(colorizer.colorize(depth_frame).get_data())
    # cv2.imshow('Depth Frame', depth_colormap)

    key = cv2.waitKey(1)
    if key == ord('q'):
        break
    
    if key == ord('s'):
        if not os.path.exists(save_path):
            os.makedirs(save_path)
        color_image = np.asanyarray(color_frame.get_data())
        depth_image = np.asanyarray(depth_frame.get_data())
        cv2.imwrite(os.path.join(save_path, 'color-image.png'), color_image)
        cv2.imwrite(os.path.join(save_path, 'depth-image.png'), depth_image)
        print("Images saved.")

    if key != ord('\r') and key != ord('\n'):
        continue

    if not color_frame or not depth_frame:
        continue

    color_image = np.asanyarray(color_frame.get_data())
    depth_image = np.asanyarray(depth_frame.get_data())

    # 转换为灰度图像
    gray_image = cv2.cvtColor(color_image, cv2.COLOR_BGR2GRAY)

    # 查找棋盘格角点
    ret, corners = cv2.findChessboardCorners(gray_image, chessboard_size)

    if ret:
        # 精确化角点位置
        corners2 = cv2.cornerSubPix(gray_image, corners, (11, 11), (-1, -1), 
            criteria=(cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 30, 0.001))

        print(f"找到棋盘格角点: {corners2.shape}")
        
        cv2.drawChessboardCorners(color_image, chessboard_size, corners2, ret)
        cv2.imshow('Color Frame', color_image)

        # 获取深度图中对应角点的深度值
        depth_values = [depth_image[int(c[0][1]), int(c[0][0])] for c in corners2]

        ret, rvec, t_board2camera = cv2.solvePnP(objp, corners2, K, dist_coeffs)
        print(f"位姿向量: {np.hstack((t_board2camera.transpose(), rvec.transpose()))}")
        print(f"平移向量: {t_board2camera.transpose()}")
        print(f"旋转向量: {rvec.transpose()}")

        # 将深度值转换为实际坐标
        coordinates = []
        # 获取相机内参
        depth_intrin = depth_frame.profile.as_video_stream_profile().intrinsics

        for i in range(len(corners2)):
            u, v = corners2[i][0]
            point = rs.rs2_deproject_pixel_to_point(depth_intrin, [u, v], depth_values[i] / 1000.0)
            coordinates.append(point)
        print("Chessboard coordinates in camera frame:")
        print(coordinates[:2])

        while True:
            key = cv2.waitKey(1)
            if key == ord('q'):
                break
            if key == ord('s'):
                # 保存坐标到文件
                with open(os.path.join(save_path, 'chessboard_coordinates.txt'), 'w') as f:
                    for coord in coordinates:
                        f.write(f"{coord[0]}, {coord[1]}, {coord[2]}\n")
                print("Coordinates saved.")
                break
    else:
        print("No chessboard found.")
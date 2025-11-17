# 文件说明：棋盘格手眼标定（眼在手外）
'''
在执行手眼标定时，需要将标定板固定在机械臂末端，相机固定在基座上。
接着控制机械臂末端位于不同的位置，记录下此时机械臂相对于基座的位姿，并使用相机拍摄标定板上的棋盘格图像。
求解 A2^{-1}A1X = XB2B1^{-1} 求解变换矩阵 X，即可得到相机相对于机械臂末端的位姿矩阵。
'''

import cv2
import numpy as np
from scipy.spatial.transform import Rotation as R
import glob
 
def pose_vectors_to_base2end_transforms(pose_vectors):
    # 提取旋转矩阵和平移向量
    R_base2ends = []
    t_base2ends = []

    count = 0
 
    # 迭代的到每个位姿的旋转矩阵和平移向量
    for pose_vector in pose_vectors:
        # 提取旋转矩阵和平移向量
        R_end2base = euler_to_rotation_matrix(pose_vector[3:])
        t_end2base = pose_vector[:3]
 
        # 将旋转矩阵和平移向量组合成齐次位姿矩阵
        pose_matrix = np.eye(4)
        pose_matrix[:3, :3] = R_end2base
        pose_matrix[:3, 3] = t_end2base
        
        count += 1

        # 求位姿矩阵的逆矩阵
        pose_matrix_inv = np.linalg.inv(pose_matrix)

        print(f"第{count}次的末端位姿矩阵\n{pose_matrix}")
        print(f"第{count}次的末端位姿矩阵逆矩阵\n{pose_matrix_inv}")
 
        # 提取旋转矩阵和平移向量
        R_base2end = pose_matrix_inv[:3, :3]
        t_base2end = pose_matrix_inv[:3, 3]
 
        # 将平移向量转换为列向量(3*1)
        t_base2end = t_base2end.reshape(3, 1)
 
        # 将旋转矩阵和平移向量保存到列表
        R_base2ends.append(R_base2end)
        t_base2ends.append(t_base2end)
 
    # # 打印旋转矩阵和平移向量的形状
    # print(np.array(R_base2ends).shape)
    # print(np.array(t_base2ends).shape)
    
    return R_base2ends, t_base2ends
 
def euler_to_rotation_matrix(pose_vector, unit='rad'): # 传入xyz外旋姿态角，单位是弧度/角度
    '''
    :param rx: x轴旋转角度
    :param ry: y轴旋转角度
    :param rz: z轴旋转角度
    :param unit: 角度单位，'deg'表示角度，'rad'表示弧度
    :return: 旋转矩阵
    '''
    rx, ry, rz = pose_vector

    if unit =='deg':
        # 把角度转换为弧度
        rx = np.radians(rx)
        ry = np.radians(ry)
        rz = np.radians(rz)
 
    # # 计算旋转矩阵Rz 、 Ry 、 Rx
    # Rx = transforms3d.axangles.axangle2mat([1, 0, 0], rx)
    # Ry = transforms3d.axangles.axangle2mat([0, 1, 0], ry)
    # Rz = transforms3d.axangles.axangle2mat([0, 0, 1], rz)
 
    # # 计算旋转矩阵R = Rz * Ry * Rx
    # rotation_matrix = np.dot(Rz, np.dot(Ry, Rx))

    # 使用scipy的Rotation模块计算旋转矩阵
    rotation_matrix = R.from_euler('xyz', [rx, ry, rz]).as_matrix()
 
    return rotation_matrix

def rotation_matrix_to_euler(T):
    """
    将 4x4 变换矩阵转换为 [x, y, z, rx, ry, rz]（X-Y-Z 欧拉角顺序，外旋）
    参数:
        T (np.ndarray): 4x4 齐次变换矩阵
    返回:
        np.array [x, y, z, rx, ry, rz]（rx, ry, rz 单位为弧度）
    """
    x, y, z = T[:3, 3]                                              # 提取平移分量 [x, y, z]
    rotation_matrix = T[:3, :3]                                     # 提取旋转矩阵（3x3 左上部分）
    euler_angles = R.from_matrix(rotation_matrix).as_euler('xyz')   # X-Y-Z 顺序欧拉角（外旋）

    return np.array([x, y, z, *euler_angles], dtype=np.float64)     # 返回结果

def read_pose_vectors_from_file(file_path = './HandEyeCalibrate/data/poses.txt'):
    """
    从文件中读取位姿向量
    参数:
        file_path (str): 文件路径
    返回:
        np.array: 位姿向量
    """
    with open(file_path, 'r') as f:
        lines = f.readlines()
 
    pose_vectors = []
    for line in lines:
        pose_vector = np.array([float(x) for x in line.split(',')])
        pose_vectors.append(pose_vector)

    return np.array(pose_vectors)/1000


############################ 输入 ################################

# 定义棋盘格参数
square_size = 5.0  # 每个格子的边长，单位mm
pattern_size = (8, 11)   # 表示标定板的内角点个数

# 定义数据路径
data_path = './HandEyeCalibrate/data-backup'

# 导入相机内参和畸变参数
# 焦距 fx, fy, 光心 cx, cy
# 畸变系数 k1, k2 
fx, fy, cx, cy = 602.631103515625, 601.4833984375, 323.832275390625, 244.25454711914062
k1, k2 = 0, 0
K = np.array([[fx, 0, cx], 
              [0, fy, cy], 
              [0, 0, 1]], dtype=np.float64)   # K为相机内参矩阵
dist_coeffs = np.array([k1, k2, 0, 0], dtype=np.float64)   # 畸变系数

# 所有图像的路径
images = glob.glob(f'{data_path}/*.jpg')

# 定义参与计算的数据数量
data_range = range(0, min(len(images), 14))

# 输入位姿数据，注意欧拉角是角度还是弧度
pose_vectors = read_pose_vectors_from_file(f'{data_path}/poses.txt')


#################################### 求解 #############################

# 准备位姿数据
obj_points = []  # 用于保存世界坐标系中的三维点
img_points = []  # 用于保存图像平面上的二维点
 
# 创建棋盘格3D坐标
objp = np.zeros((np.prod(pattern_size), 3), dtype=np.float32)
objp[:, :2] = np.mgrid[0:pattern_size[0], 0:pattern_size[1]].T.reshape(-1, 2) * square_size

mis_images = []
succ_pose_vectors = []
show_flg = False

# 迭代处理图像
det_success_num = 0  # 用于保存检测成功的图像数量
for image in data_range:
    img = cv2.imread(f"{data_path}/image_{image}.jpg")   # 读取图像
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)   # RGB图像转换为灰度图像
    
    # 棋盘格检测
    ret, corners = cv2.findChessboardCorners(gray, pattern_size)
    
    if ret:
        # print(f"成功检测到图像{image}")
        det_success_num += 1
        # 如果成功检测到棋盘格，添加图像平面上的二维点和世界坐标系中的三维点到列表
        obj_points.append(objp)
        img_points.append(corners)
        succ_pose_vectors.append(pose_vectors[image])

        if show_flg :
            # 绘制并显示角点
            cv2.drawChessboardCorners(img, pattern_size, corners, ret)
            cv2.imshow('img', img)
            cv2.waitKey(500)
    else:
        mis_images.append(image)
        print(f'未检测到棋盘格{image}')
        
pose_vectors = succ_pose_vectors
cv2.destroyAllWindows()
# # 打印obj_point和img_point的形状
print(np.array(obj_points).shape)
print(np.array(img_points).shape)

# 求解标定板位姿
R_board2cameras = []  # 用于保存旋转矩阵
t_board2cameras = []  # 用于保存平移向量
# 迭代的到每张图片相对于相机的位姿
for i in range(det_success_num):
    # rvec：标定板相对于相机坐标系的旋转向量
    # t_board2camera：标定板相对于相机坐标系的平移向量
    ret, rvec, t_board2camera = cv2.solvePnP(obj_points[i], img_points[i], K, dist_coeffs) 
    print(f"第{i}张图片的旋转向量: {rvec.transpose()}")
    
    # 将旋转向量(rvec)转换为旋转矩阵
    # R：标定板相对于相机坐标系的旋转矩阵
    R_board2camera, _ = cv2.Rodrigues(rvec)   # 输出：R为旋转矩阵和旋转向量的关系  输入：rvec为旋转向量
    print(f"第{i}张图片的旋转矩阵: \n{R_board2camera}")
    theta = np.linalg.norm(rvec)
    if theta < 1e-6:
        print("旋转角度接近 0，无实际旋转")
    else:
        n = rvec / theta  # 单位旋转轴
        print(f"旋转角度: {theta} 弧度 ≈ {np.degrees(theta):.2f}°")
        print(f"旋转轴: {n}")
        
    # 将标定板相对于相机坐标系的旋转矩阵和平移向量保存到列表
    R_board2cameras.append(R_board2camera)
    t_board2cameras.append(t_board2camera)
 
# # 打印R_board2cameras和t_board2cameras的形状
print("R_board2cameras Shape:", np.array(R_board2cameras).shape)
print("t_board2cameras Shape:", np.array(t_board2cameras).shape)
# print("R_board2cameras:", np.array(R_board2cameras))
# print('t_board2cameras:', np.array(t_board2cameras))
 
# 求解手眼标定
# R_base2end：机械臂基座相对于机械臂末端的旋转矩阵
# t_base2end：机械臂基座相对于机械臂末端的平移向量
R_base2ends, t_base2ends = pose_vectors_to_base2end_transforms(pose_vectors)
 
print("R_base2end Shape:", np.array(R_base2ends).shape)
print("t_base2end Shape:", np.array(t_base2ends).shape)
# print("R_base2end:", np.array(R_base2ends))
# print('t_base2ends:', np.array(t_base2ends))

# R_camera2base：相机相对于机械臂基座的旋转矩阵
# t_camera2base：相机相对于机械臂基座的平移向量
R_camera2base, t_camera2base = cv2.calibrateHandEye(R_base2ends, t_base2ends, 
                                                    R_board2cameras, t_board2cameras)


#############################    输出    #############################

# 将旋转矩阵和平移向量组合成齐次位姿矩阵
T_camera2base = np.eye(4)
T_camera2base[:3, :3] = R_camera2base
T_camera2base[:3, 3] = t_camera2base.reshape(3)
 
# 输出相机相对于机械臂基座的旋转矩阵和平移向量
print("Camera to base rotation matrix:")
print(R_camera2base)
print("Camera to base translation vector:")
print(t_camera2base)
 
# 输出相机相对于机械臂基座的位姿矩阵
print("Camera to base pose matrix:")
np.set_printoptions(suppress=True)  # suppress参数用于禁用科学计数法
print(T_camera2base)
print("Camera to base pose euler angles:")
print(rotation_matrix_to_euler(T_camera2base).tolist())

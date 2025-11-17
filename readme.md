### 1 任务概述
1. 基于深度相机，使用FoundationPose等空间视觉模型进行目标检测；
2. 使用机械臂对指定的目标进行抓取；
3. 基于指令的抓取控制；
4. 基于大语言模型的操作控制

### 2 开发流程

#### 2.1 机械臂控制

1. 了解实物机械臂的控制方式，0.5d
2. 搭建机械臂控制环境，实现对于单个关节的控制, 0.5d
3. 建立DH参数表，得到正运动学解，能够给予关节角实现对于机械臂的位姿控制
4. 得到逆运动学解，得到对于机械臂位姿的解，能够实现对于机械臂的关节控制
5. 基于始末位姿，实现对于机械臂运动的末端轨迹规划

#### 2.2 目标检测

1. 明确所使用的摄像头；
2. 对摄像头参数进行校正（）；1day
3. 明确场景环境目标；
4. 确定目标检测模型，如FoundationPose等；1day
5. 训练目标检测模型，并保存模型参数；2-3day
6. 指令设计，Json格式，包含目标名称、目标位置、目标颜色、移动目的地等信息

#### 2.3 语音控制

1. 确定语音识别模型，如WaveNet等；
2. 训练语音识别模型，并保存模型参数；1-2day
3. 设计语音控制的json格式；
4. 识别语音，使用LLM获取输出指令，输出为json格式。

### 3 方案选择
1. 摄像头：RealScene D435，
2. 语言平台：python
3. 手眼标定方法：
   1. RealScene Github: https://github.com/IntelRealSense/realsense-ros/tree/ros1-legacy
   2. 张正友标定法，标定参考：https://github.com/leo038/hand_eye_calibrate
   3. 直接求解，考虑到相机和机械的基坐标是相对固定的，可以通过直接求解的方式得到相机和机械的相对位姿及位置向量，进而解得变换矩阵
4. 目标检测模型：YoLO不适用3D环境，使用PnP或GDR-Net、DreamUp3D、FoundationPose
   1. PnP：PnP算法，基于单目相机，通过计算相机内参矩阵，将3D点投影到图像平面，再通过计算旋转向量和平移向量，得到相机和机械的相对位姿及位置向量，进而解得变换矩阵
   2. PoseCNN：基于3D点云，通过计算点云的法向量，得到相机和机械的相对位姿及位置向量，进而解得变换矩阵
   3. YOLO6D：https://blog.csdn.net/weixin_54470372/article/details/130658105
   4. GraspNet: https://blog.csdn.net/weixin_40514381/article/details/142184839
   5. https://blog.csdn.net/A080807/article/details/147265084
   6. FoundationPose：https://github.com/NVlabs/FoundationPose
   7. GDR-Net：
       1. https://blog.csdn.net/qq_41204464/article/details/138345516
       2. 论文：https://openaccess.thecvf.com/content/CVPR2021/papers/Wang_GDR-Net_Geometry-Guided_Direct_Regression_Network_for_Monocular_6D_Object_Pose_CVPR_2021_paper.pdf
       3.  code：https://github.com/THU-DA-6D-Pose-Group/GDR-Net
5. 语音识别模型：已经用speech_recognition包实现语音文字的读取，使用open api调用gpt3.5实现对于文本的理解和处理，但是语音转文字的识别正确率不够高，未来考虑WaveNet/openai whisper/openai api/讯飞星火模型进行改进，阿里的魔塔？


https://www.bilibili.com/video/BV1wZQdYAEjo?spm_id_from=333.788.videopod.sections&vd_source=120eff0ec3cfd4dd2d9e1e42c384199e

https://github.com/dehaozhou/Dehao-Zhou

## 1 Guidance
### 1 软件包的安装
1. pyrealsense2库的安装
前往 PyPI 官网下载 pyrealsense2 的 .wml 文件，链接如下：
https://pypi.org/project/pyrealsense2/#files

使用本地源安装
```
pip install \path/to/pyrealsense2-*.whl
```
2. opencv库的安装
   库名称为opencv-python

### 2 手眼标定
1. 坐标轴
   机械臂坐标轴为xyz轴，x轴为水平向左，y轴为水平向后，z轴为垂直向上；姿态角为xyz，均以逆时针为正，外旋，xyz表示；内旋XYZ表示，内旋跟随变换的轴旋转，外旋跟随固定的轴旋转
   相机坐标轴为xyz轴，x轴为水平向右，y轴为垂直向后，z轴为垂直向下；
2. 单位
   机械臂坐标的单位为 mm
   相机坐标坐标的单位为 m
   棋盘格单位尺寸 2.2cm
3. 控制指令
   机械臂位置控制指令单位为 mm及rad，均保留三位小数
4. 变换参数
   发送指令：{"command":"get_current_arm_state"}
   反馈：{"state":"current_arm_state","arm_state":{"joint":[100,200,300,400,500,600],"pose":[100000,200000,30000,400,500,600],"arm_err":0,"sys_err":0}}
   手动定位：-15.59, -210, -60, -math.pi / 180 * 53.51, math.pi, 0.0
5. 相机相关
    焦距 fx, fy, 光心 cx, cy
    畸变系数 k1, k2
    fx, fy, cx, cy = 602.631103515625, 601.4833984375, 323.832275390625, 244.25454711914062
    k1, k2 = 0, 0
    K = np.array([[fx, 0, cx], 
                [0, fy, cy], 
                [0, 0, 1]], dtype=np.float64)   # K为相机内参矩阵
    dist_coeffs = np.array([k1, k2, 0, 0], dtype=np.float64)   # 畸变系数

### 3 物体识别
 1. 在wsl中使用Windows相机
   https://learn.microsoft.com/zh-cn/windows/wsl/connect-usb
   在Windows下运行'usbipd list', 'sudo usbipd bind --busid 4-4'设置设备共享
   运行'usbipd attach --wsl --busid <busid>'共享到wsl
   在wsl运行 'lsusb'查看设备
   在wsl需要额外使用 'sudo chmod 666 /dev/video0' 命令赋予权限
   使用 'ffplay -f v4l2 -input_format mjpeg -fflags nobuffer -flags low_delay \
       -framedrop -video_size 640x480 -i /dev/video0' 命令成功

    https://develop.realman-robotics.com/robot4th/json/endTool/

### 4 机械臂控制
    192.168.4.48 左臂；192.168.4.49 右臂
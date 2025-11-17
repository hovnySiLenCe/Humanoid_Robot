print("[INFO] 正在导入运动控制库")
import socket
from scipy.spatial.transform import Rotation as R
import json
import math
import numpy as np
import time
from multiprocessing import Process, Queue
print("[INFO] 导入运动控制库成功")

class MotionController:
    def __init__(self, arm_type = 'left', address='192.168.33.80', port=8080, 
                 trans_param = None, realRun=True):
        arm_type = arm_type.upper()
        self.id = 0 if arm_type == 'LEFT' else 1
        self.arm_type = arm_type
        self.client_socket = None
        self.create_socket_client(address, port)

        """
        # p1: 12.487 -54.808 299 0 1.57 0
        # a1: -28077, -461238, -129712, -2941, -702, -2953

        # p2: -59.772 14.182 175.000 0 1.57 0
        # a2：83304, -310981, -134396, -2024, -977, 1819

        # p3: 29.536 46.845 269.000 0 1.57 0
        # a3: -41587, -389579, -205561, -2131, -897, 2192

        # calc: -15.81571094,-179.42451826,-43.00659689   -2.03878807   -0.05810405  3.04556682
        # calc2: -16.92588216, -179.4014759, -43.12473991, -2.03898045, -0.057342, 3.04600438
        # calc3: -15.8157109440942, -179.42451825766886, -43.00659689054767, -2.038788066668819, -0.05810405462762214, 3.0455668229136528

        # self.transform_param = np.array([-15.59, -168.262, -60, math.pi / 180 * 64.74, math.pi, 0.0])  # 从机械臂坐标指向相机坐标的变换参数，Manual
        # self.transform_param = np.array([-25.294686634845263, -183.47980984165838, -32.57498361529462, -2.1181614283137695, -0.1392180982628295, 3.08154114589713])
        # -15.816, -179.425, -43.007, -2.039, -0.058, 3.046
        # -100.478, 186.778, -30.603, -2.105, 0.042, 0.029
        # Claw: -78.309 88.3 350  2.3066e-10  -0.023335  -1.6778
        # Claw2: 51.544, -11.414, 323 2.3066e-10  -0.023335  -1.6778
        # Edge:  -108.97571563720703, 28.675376892089844, 327.0, 4.136419806677338e-08, -1.1121817189266903, -1.4419292740719545
        # right Edge: 56.037, 16.388, 248.000, 0.000, 0.318, -1.092
        # Z = 0
        # [left Controller] 转换后的原始全局位姿参数: 
        # [22.18926748 -456.8815231 -283.84351591 2.827543 -1.05302616 -1.34298164]
        # [left Controller] 考虑手后的全局位姿参数: 
        # [38.71035112 -357.16952037 -207.6229786 2.827543 -1.05302616 -1.34298164]


        # Z = 180
        [left Controller] 转换后的原始全局位姿参数: 
        [22.18926748 -456.8815231 -283.84351591 2.827543 -1.05302616 -1.34298164]
        [left Controller] 考虑手后的全局位姿参数: 
        [34.23904429 -337.8832967 -242.37997778 -2.827543 1.05302616 1.79861101]
        """

        self.trans_parm_set = [[-15.8157109440942, -179.42451825766886, -43.00659689054767,
                          -2.038788066668819, -0.05810405462762214, 3.0455668229136528],
                         [-100.47771136084042, 186.77789092009016, -30.603039786042295,
                          -2.1052038072065127, 0.04152275365120017, 0.029101860304698857]]
    
        if trans_param == None:
            trans_param = self.trans_parm_set[self.id]

        self.transform_param = np.array(trans_param)
        self.transform_matrix = self.euler_xyz_to_matrix_4x4(self.transform_param)  # 获取变换矩阵

        # common: -99.228, -36.296, 164.500, 0.5250535, 2.13979880e-04, 1.64848410
        # finger: -83.487, 12.132, 206.774, 0.755, 0.247, 0.193
        self.hand_para_set = [[-89.228, -36.296, 164.500, 0.5250535, 2.13979880e-04, 1.64848410],
                         [-36.540, -109.656, 166.927, -0.927, -0.114, -0.192]]
        
        self.finger_pare_set = [[-83.487, 12.132, 206.774, 0.755, 0.247, 0.193],
                            [-83.487, 12.132, 206.774, 0.755, 0.247, 0.193]]
        
        # 左手计算： -99.228 -36.296 164.500  0.5250535 2.13979880e-04  1.64848410

        self.hand_para = self.hand_para_set[self.id]
        self.hand_trans_matrix = self.euler_xyz_to_matrix_4x4(self.hand_para)
        self.hand_trans_matrix_inv = np.linalg.inv(self.hand_trans_matrix)
        
        print(f"[{self.arm_type} Controller: Init] 参数初始化完成")
        print(f"\t>> 变换向量为: {str([round(float(x), 3) for x in self.transform_param.tolist()])}")
        print(f"\t>> 手部向量为: {str([round(float(x), 3) for x in self.hand_para])}")
        # print(f"\t\t>> 手部变换矩阵为: {str(self.hand_trans_matrix)}")
        # print(f"\t\t>> 手部变换逆矩阵为:\n {self.hand_trans_matrix_inv}")
        # print(f"\t>> 变换矩阵为:\n {self.transform_matrix}")

        self.init_pose_set = np.array([[472.369, -24.714, 96.003, 0.159, 0.089, 0.029],
                                       [472.379, 24.707, 95.998, -0.159, 0.089, -0.029]])

                                       # [472.379, 24.707, 95.998, -0.082, -0.162, -1.578]
        self.init_joint = [-2.871, -63.220, 123.778, 27.198, 26.630, -202.721]
        self.init_pose = np.array([472.369, -24.714, 96.003, 0.159, 0.089, 0.029])
        if self.id:
            self.init_pose = self.left2right(self.init_pose)
            self.init_joint = [2.871, -63.220, 123.778, -27.198, 26.630, 112.721]
        # self.init_pose = self.init_pose_set[self.id]
        print(f"[{self.arm_type} Controller: Init] 运动到初始关节角：{self.init_joint}")
        if realRun :
            # self.move_pose(self.init_pose, False, v = 45)
            self.move_joint(self.init_joint, v = 45)
            self.set_hand_seq("open")

        self.action_seqs = dict()
        # 438.293 353.727 -86.485 -1.959 -0.644 0.625
        self.action_seqs['grasp'] = [
            ['arm', [382.982, -360.704, -98.103, 1.902, 0.277, -0.500, 0]],
            ['hand', 'prepare'],
            ['arm', [-78.309, 88.3, 350, 2.3066e-10, -0.023335, -1.6778, 1]],
            ['hand', 'big']
        ]

        print(f"[{self.arm_type} Controller: Init] 正在启动进程...")
        # self.cmd_queue = Queue()
        # self.process = Process(target=self.arm_worker, args=(self, ))
        self.running = True
        # self.process.start()
        print(f"[{self.arm_type} Controller: Init] 启动进程成功")
        self.first_flag = True
        print(f"[{self.arm_type} Controller: Init] ------- Initialized --------")

    def left2right(self, pose):
        pose[1] = -pose[1]
        pose[3] = -pose[3]
        pose[5] = -pose[5]
        matrix = R.from_euler('xyz', pose[-3:]).as_matrix()
        trans_matrix = R.from_euler('xyz', [0, 0, -math.pi/2]).as_matrix()
        matrix = np.dot(matrix, trans_matrix)
        pose[-3:] = R.from_matrix(matrix).as_euler('xyz')
        return pose

    def add_action2seqs(self, action_name, action_type, action_para):
        if action_name not in self.action_seqs: 
            self.action_seqs[action_name] = []
        self.action_seqs[action_name].extend((action_type, action_para))

    def run_action(self, action_name: str):
        for action_type, action_para in self.action_seqs[action_name]:
            self.run_action_type(action_type, action_para)
    
    def run_action_type(self, action_type, action_para):
        if action_type == "arm":
            pose = action_para[:6]
            if self.arm_type == 'RIGHT':
                pose = self.left2right(pose)
            self.move_pose(pose, action_para[-1])
        elif action_type == "hand":
            self.set_hand_seq(action_para)
    
    def map_hand2num(self, hand_state):
        if hand_state == "open":
            return 1
        elif hand_state == "small":
            return 2
        elif hand_state == "median":
            return 3
        elif hand_state == "big":
            return 4
        elif hand_state == "prepare":
            return 10
        elif hand_state == "finger":
            return 11
        elif hand_state == "dianzan":
            return 6
        elif hand_state == "tight":
            return 7
        elif hand_state == "ok":
            return 5
        else:
            return 1
    def move_pose(self, pose, isTransform=True, type="movej_p", v = 20) -> str:
        """
        移动机械臂到指定位姿
        :param pose: 目标位姿数组 [x, y, z, rx, ry, rz]， list 和 ndarry 都行
        :return: 发送的命令字符串
        """
        if isinstance(pose, list): pose = np.array(pose)
        local = "相机" if isTransform else "全局"
        print(f"[{self.arm_type}: Process] 移动到{local}位姿: {np.round(pose,3).tolist()}")
        pose_params = self.camera_pose_to_global(pose) if isTransform else pose
        command = self.command_encoder(type, pose_params, v)
        return self.send_command(command)
    
    def move_joint(self, joint, v=20) ->str:
        """
        移动机械臂到指定关节
        :param joint: 目标关节数组 [j1, j2, j3, j4, j5, j6]
        :return: 命令字符串
        """
        command = self.command_encoder('movej', joint, v)
        return self.send_command(command)
    def set_hand_seq(self, seq_num, block=0) :
        if isinstance(seq_num, str):
            seq_num = self.map_hand2num(seq_num)
        print(f"[{self.arm_type}: Process] 设置手部动作序列为: {seq_num}")
        self.send_command(f'{{"command":"set_hand_seq","seq_num":{seq_num},"block":1}}')
        time.sleep(1.5)
        # self.wait_for_completion()
        # {"command":"set_hand_seq","seq_num":1,"block":true}

    def receive_response(self):
        """接收机械臂的响应"""
        try:
            data = self.client_socket.recv(1024)
            if data:
                response_str = data.decode('utf-8').strip()
                try:
                    # 可能收到多个JSON对象，尝试解析最后一个
                    json_responses = [json.loads(resp) for resp in response_str.split('\r\n') if resp.strip()]
                    print(f"[{self.arm_type}: Process] 服务器响应: {json_responses}")
                    if json_responses:
                        return json_responses[-1]  # 返回最后一个响应
                except json.JSONDecodeError:
                    print(f"[{self.arm_type}: Process] 无法解析JSON响应: {response_str}")
            return None
        except socket.timeout:
            print(f"[{self.arm_type}: Process] 接收响应超时")
            return None
        except Exception as e:
            print(f"[{self.arm_type}: Process] 接收响应失败: {e}")
            return None
    def wait_for_completion(self, timeout=10):
        """等待动作完成"""

        start_time = time.time()
        
        while time.time() - start_time < timeout:
            response = self.receive_response()
            if response: 
                if "trajectory_state" in response:
                    if response["trajectory_state"] in [1, 'True', 'true']:
                        return True, response
                    return False, response
                if "set_state" in response:
                    if response["set_state"] in [1, 'True', 'true']:
                        return True, response
                    return False, response
                if "state" in response:
                    if response["state"] == "current_arm_state" :
                        return True, response
            time.sleep(0.1)
        
        print(f"[{self.arm_type}: Process] 手臂等待动作完成超时")
        return False, response
    def send_command(self, command: str) -> str:
        
        if self.client_socket is None:
            print(f"{self.arm_type}: Error] 没有与服务器建立连接")
            return None
        try:
            # 发送数据到服务器
            self.client_socket.sendall(command.encode('utf-8') + b'\r\n')
            print(f"[{self.arm_type}: Process] 已发送命令: {command}")
            # {"command":"movej_p","pose":[100000,-400000,-200000,1000,-1000,0],"v":50,"r":0} # 关节位姿
            # {"command":"movel_p","pose":[-20561,-338849,-334582,-2162,-161,2408],"v":50,"r":0} # 笛卡尔位姿}
            # {"command":"movej","joint":[10100,200,20300,30400,500,20600],"v":50,"r":0} # 关节角度
            # {"command":"movej","joint":[0, -90000, 0 , 0, 0, 0],"v":20,"r":0}
            
            return self.wait_for_completion()
            # 从服务器读取响应
            # response = self.client_socket.recv(1024).decode('utf-8').strip()
            # print(f"[{self.arm_type}: Process] 服务器响应: {response}")
            # return response
        except socket.timeout:
            print(f"[{self.arm_type}: Process] 发送命令超时")

    def command_encoder(self, command, params, v: int = 20, r: int = 0) -> str:
        """
        编码发送的命令
        :param command: 命令类型（如'movej_p', 'movel_p', 'movej'等）
            'movej': 关节角度
            'movel': 直线运动到目标位姿
            'movej_p': 关节位姿
        :param params: 位姿或关节角度列表
        :param v: 速度（默认20）
        :param r: 交融半径默认为0（无效）
        :return: 编码后的命令字符串
        """
        if command not in ['movej_p', 'movel', 'movej']:
            raise ValueError(f"[{self.arm_type}: Process] 命令必须是'movej_p', 'movel_p'或'movej'之一")
        
        if isinstance(params, list): params = np.array(params)
        params_type = 'pose' if command in ['movej_p', 'movel'] else 'joint'
        params = np.round(params * 1000)
        params = params.astype(int).tolist()  # 转换为整数列表
        return f'{{"command":"{command}","{params_type}":{params},"v":{v},"r":{r}}}'
    def query_status(self) -> str:
        """
        查询机械臂状态
        :return: 状态字符串
        """
        print(f"[{self.arm_type}: Process] 查询机械臂状态...")
        command = '{"command":"get_current_arm_state"}'
        _, response_json = self.send_command(command)
        if response_json == None:
            return ''
        # response_json = json.loads(response)
        if 'arm_state' in response_json:
            arm_state = response_json['arm_state']
            print(f"机械臂状态: {arm_state}")
        else:
            print("未能获取机械臂状态")
        return command
    
    def set_transform_param(self, transform_param: list) -> None:
        self.transform_param = np.array(transform_param)
        self.transform_matrix = self.euler_xyz_to_matrix_4x4(self.transform_param)
        print("已更新变换参数为: ", self.transform_param)
        print("变换矩阵已更新为:\n", self.transform_matrix)

    def set_hand_param(self, hand_param: list) -> None:
        self.hand_trans_matrix = self.euler_xyz_to_matrix_4x4(np.array(hand_param))
        self.hand_trans_matrix_inv = np.linalg.inv(self.hand_trans_matrix)
    def camera_pose_to_global(self, pose):
        """
        将 pose 参数转换为列表
        :param pose: pose 参数，可以是列表或元组
        :return: 转换后的 pose 参数列表 in np.array
        """
        # print(f"原始 pose 参数: {pose}")

        # 相机旋转矩阵
        pose_matrix_in_cam = self.euler_xyz_to_matrix_4x4(pose)

        pose_matrix_global = np.dot(self.transform_matrix, pose_matrix_in_cam)
        pose_params_global = self.matrix_4x4_to_euler_xyz(pose_matrix_global)

        print(f"[{self.arm_type}: Process] 转换后的原始全局位姿参数: {pose_params_global}")

        hand_matrix_global = np.dot(pose_matrix_global, self.hand_trans_matrix_inv)
        hand_params_global = self.matrix_4x4_to_euler_xyz(hand_matrix_global)

        print(f"[{self.arm_type}: Process] 考虑手后的全局位姿参数: {hand_params_global}")

        return hand_params_global

    def matrix_4x4_to_euler_xyz(self, T):
        """
        参数: T (np.ndarray): 4x4 齐次变换矩阵
        返回: np.array [x, y, z, rx, ry, rz]（rx, ry, rz 单位为弧度）
        """
        x, y, z = T[:3, 3]
        rotation_matrix = T[:3, :3]
        euler_angles = R.from_matrix(rotation_matrix).as_euler('xyz')
        
        # (4) 组合成 [x, y, z, rx, ry, rz] -2131, -897, 2192
        return np.array([x, y, z, *euler_angles], dtype=np.float64)
    def euler_xyz_to_matrix_4x4(self, transform_params):
        """
        参数: transform_params (list): [x, y, z, rx, ry, rz]
        返回: np.ndarray: 4x4 齐次变换矩阵
        """
        x, y, z, rx, ry, rz = transform_params
        rotation = R.from_euler('xyz', [rx, ry, rz]).as_matrix()
        transform_matrix = np.eye(4)
        transform_matrix[:3, :3] = rotation
        transform_matrix[:3, 3] = [x, y, z]
        return transform_matrix

    def create_socket_client(self, server_address: str, port: int) -> None:
        try:
            # 创建套接字并连接到服务器
            self.client_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self.client_socket.settimeout(0.5)
            self.client_socket.connect((server_address, port))
            print(f"[{self.arm_type} Controller: Init] 已连接到服务器: {server_address} 在端口 {port}")
            self.client_socket.settimeout(10)
        except socket.timeout:
            print(f"[{self.arm_type} Controller: Error] 连接超时: 无法连接到服务器 {server_address}:{port}")
        except socket.error as e:
            print(f"套接字错误: {e}")
        except Exception as e:
            print(f"错误: {e}")

    def close_connection(self):
        if self.client_socket:
            self.client_socket.close()
            print(f"[{self.arm_type}: INFO] 连接已关闭")
            
    def __del__(self):
        self.close_connection()

    def demo(self, pose, type = 'big'):
        self.to_grasp(pose, type)
        time.sleep(1)
        if self.first_flag:
            if self.arm_type == 'LEFT':
                target_pose = [205.116, -564.468, -187.600, 1.770, 0.309, -0.170]
            else:
                target_pose = [166.612, 541.522, -209.370, -1.763, -1.072, 0.599]
            self.to_place(target_pose)
            self.set_hand_seq('prepare')
            if self.arm_type == 'LEFT': self.left()
            else: self.right()
            self.first_flag = False
        else:
            if self.arm_type == 'LEFT':
                target_pose = [195.116, -564.468, -87.600, 1.770, 0.309, -0.170]
            else:
                target_pose = [166.612, 541.522, -99.370, -1.763, -1.072, 0.599]
            self.to_drop(target_pose)
        time.sleep(1)
        self.to_prepare()
        time.sleep(1)

    def demo_finger(self, pose):
        self.to_grasp(pose, 'finger')
        time.sleep(1)
        if self.first_flag:
            self.to_place([234.728, -295.201, -33.812, 2.390, -0.612, -1.189])
            self.first_flag = False
            self.set_hand_seq("prepare")
        else:
            self.to_drop([234.728, -295.201, 53.812, 2.390, -0.612, -1.189])
        time.sleep(1)
        self.up(70)
        self.to_prepare()
        time.sleep(1)
        
    def to_grasp(self, target_pose, type = 'big'):
        print(f"[{self.arm_type}: Process] ------- to grasp ------")
        # action_seq = self.action_seqs['grasp']
        self.to_prepare()
        self.set_hand_seq("prepare")
        self.move_pose(target_pose[:6])
        self.set_hand_seq(type)
        self.up(125)
        # self.action_seqs['grasp'][2][1] = target_pose
        # self.action_seqs['grasp'][3][1] = type
        # if self.arm_type == 'RIGHT':
        #     action_seq[0][1] = self.left2right(action_seq[0][1])
        # self.run_action('grasp')
        print(f"[{self.arm_type}: Process] ------- to grasp done ------")
        # self.up()
        
        # 158319, -583685, -143987, 1839, 383, -81
        # 115.935, -523.156, -192.073, 1.712, 0.380, -0.040
        # common: [205.116, -564.468, -187.600, 1.770, 0.309, -0.170]
    def to_place(self, target_pose = [205.116, -564.468, -187.600, 1.770, 0.309, -0.170]):
        pose = target_pose.copy()
        # if self.arm_type == 'RIGHT' :
            # pose = self.left2right(pose)
        # self.up(150, 20)
        pass_pose = pose.copy()
        pass_pose[2] += 150 # 抬高50mm
        self.move_pose(pass_pose, False)
        self.move_pose(pose, False)
        # self.to_release()
        # self.set_hand_seq("open")
        
        # common: [205.116, -564.468, -87.600, 1.770, 0.309, -0.170]
    def to_drop(self, target_pose = [205.116, -564.468, -87.600, 1.770, 0.309, -0.170]):
        print(f"[{self.arm_type}: Process] ------- to drop ------")
        pose = target_pose.copy()
        # if self.arm_type == 'RIGHT' :
            # pose = self.left2right(pose)
        # self.up(150, 20)
        pass_pose = pose.copy()
        pass_pose[2] += 110
        self.move_pose(pass_pose, False)
        self.move_pose(pose, False)
        self.set_hand_seq("open")
        print(f"[{self.arm_type}: Process] ------- to drop done------")
    
    def to_prepare(self, pose = None):
        joint = []
        if self.arm_type == 'LEFT' :
            joint = [90.715, 9.011, 90.261, 37.352, 29.966, -229.79]
        else:
            joint = [-90.715, 9.011, 90.261, -37.352, 29.966, 139.79]
        self.move_joint(joint)
        # 90.715, 9.011, 90.261, 37.352, 29.966, -29.788
        
        # prepare_pose = [382.982, -360.704, -48.103, 1.902, 0.277, -0.500]
        # if pose is None:
        #     pose = prepare_pose.copy()
        # if self.arm_type == 'RIGHT' :
        #     pose = self.left2right(pose)
        # self.move_pose(pose, False)

    def to_release(self):
        self.set_hand_seq("prepare")
        self.left()
        # self.set_hand_seq("open")

    def loose(self):
        self.set_hand_seq("open")

    def tight(self):
        self.set_hand_seq("tight")
    
    def dianzan(self):
        self.set_hand_seq("dianzan")

    def set_ok(self):
        self.set_hand_seq("ok")
    
    def left(self, offset = 10, v = 20):
        offset = abs(offset)
        if self.arm_type == 'RIGHT': 
            offset = -offset
        command = f'{{"command":"set_pos_step","step_type":"x_step","step":{int(offset*1000)},"v":{v}}}'
        return self.send_command(command)
    # {"command":"set_pos_step","step_type":"x_step","step":-5000,"v":10}
    
    def right(self, offset = 10, v = 20):
        offset = abs(offset)
        if self.arm_type == 'LEFT': 
            offset = -offset
        command = f'{{"command":"set_pos_step","step_type":"x_step","step":{int(offset*1000)},"v":{v}}}'
        return self.send_command(command)
    
    def forward(self, offset = 50, v = 20):
        offset = abs(offset)
        if self.arm_type == 'LEFT': 
            offset = -offset
        command = f'{{"command":"set_pos_step","step_type":"y_step","step":{int(offset*1000)},"v":{v}}}'
        return self.send_command(command)
    
    def backward(self, offset = 50, v = 20):
        offset = abs(offset)
        if self.arm_type == 'RIGHT': 
            offset = -offset
        command = f'{{"command":"set_pos_step","step_type":"y_step","step":{int(offset*1000)},"v":{v}}}'
        return self.send_command(command)

    def up(self, offset = 150, v = 20):
        '''
        offset in mm, postive
        '''
        offset = abs(offset)
        command = f'{{"command":"set_pos_step","step_type":"z_step","step":{int(offset*1000)},"v":{v}}}'
        return self.send_command(command)
    
    def down(self, offset = 150, v = 20):
        '''
        offset in mm, negative
        '''
        offset = -abs(offset)
        command = f'{{"command":"set_pos_step","step_type":"z_step","step":{int(offset*1000)},"v":{v}}}'
        return self.send_command(command)
    def reset(self):
        print(f"[{self.arm_type}: Process] ------- reset ------")
        self.set_hand_seq("open")
        self.move_joint(self.init_joint, v = 45)
        self.move_joint([0, -90, 0, 0, 0, 0], v = 45)
        print(f"[{self.arm_type}: Process] ------- reset done ------")

            
def main() :
    choice = input("请选择机器人 (0: left/ 1:right): ")
    if choice == "0":
        pose_controller = MotionController('left', '192.168.4.48', realRun=True)
    else:
        pose_controller = MotionController('right', '192.168.4.49', realRun=True)
    import re
    # pose_controller.to_prepare()
    while True:
        print("\n\n========= 标定测试程序 =========")
        print("1. 输入相机位姿控制机械臂移动")
        print("2. 读取机械臂状态（关节角、末端位姿）")
        print("3. 机械臂通讯")
        print("4. 修改变换参数")
        print("5. 退出")
        print("6. 修改手部参数")
        print("7. 抓取测试")
        print("8. 复位")
        
        choice = input("请选择测试方式 (1-8): ")

        # [119.1728487610817, 136.57315075397491, 556.0000538825989], 0.5560000538825989
        # [12.487, -54.808, 299], 0.2990000247955322
        # -28077, -461238, -129712, -2941, -702, -2953

        if choice == "1":
            pose = np.array(re.split(r'[,\s]+', input("请输入目标位姿 (格式为 x y z rx ry rz, 单位mm): ")), dtype=float)
            pose_controller.move_pose(pose)
        elif choice == "2":
            pose_controller.query_status()
        elif choice == "3":
            command = input("请输入命令: ")
            pose_controller.send_command(command)
        elif choice == "4":
            new_transform_param = re.split(r'[,\s]+', input("请输入新的变换参数 (格式为 x y z rx ry rz，单位mm):"))
            pose_controller.set_transform_param([float(param) for param in new_transform_param])
        elif choice == "5":
            # pose_controller.close_connection()
            # pose_controller.stop()
            print("退出测试程序")
            return
        elif choice == "6":
            new_transform_param = re.split(r'[,\s]+', input("请输入新的手部参数 (格式为 x y z rx ry rz，单位mm):"))
            pose_controller.set_hand_param([float(param) for param in new_transform_param])
        elif choice == "7":
            pose = np.array(re.split(r'[,\s]+', input("请输入目标位姿 (格式为 x y z rx ry rz, 单位mm): ")), dtype=float)
            pose_op = np.hstack((pose, np.array([1])))
            pose_controller.to_grasp(pose_op)
        elif choice == '8':
            pose_controller.reset()
        elif choice == "9":
            # 左finger
            #  2.9163     -523.06     -204.41      2.6941     -1.2524     -1.1995
            # 170.696, -460.851, -70.796, 2.212, -0.963, -1.475
            # 左finger
            # 73.946 -429.11 -204.74 2.6941 -1.2524 -1.1995
            # 254.294 -359.739 -174.971 1.759 0.338 -0.562
            # 254303, -359745, -174.981, 1759, 0.338, -0.561
            end_pose = np.array(re.split(r'[,\s]+', input("请输入末端位姿(单位mm): ")), dtype=float)
            real_pose = np.array(re.split(r'[,\s]+', input("请输入真实末端位姿(单位mm): ")), dtype=float)
            real_matrix = pose_controller.euler_xyz_to_matrix_4x4(real_pose)
            end_matrix = pose_controller.euler_xyz_to_matrix_4x4(end_pose)
            real_matrix_inv = np.linalg.inv(real_matrix)
            hand_matrix = np.dot(real_matrix_inv, end_matrix)
            hand_pose = pose_controller.matrix_4x4_to_euler_xyz(hand_matrix)
            print(f"transform params: {', '.join(['{:.3f}'.format(float(x)) for x in hand_pose])}")
            # 右臂
            # -31.944      430.15     -195.59      3.0444      -1.218      1.7356
            # 170.945, 435.189, -189.677, -1.851, -1.103, 1.247
        else:
            print("无对象")

if __name__ == "__main__":
    main()

from MotionController.MotionController import MotionController
from objectDetector import ObjectDetector
from VoiceInteractor.CommandLLM import CommandLLM
from VoiceInteractor.SpeechRecognizor import SpeechRecognizor
from config import cfgs
from multiprocessing import Process, Queue
import numpy as np
import time

def arm_worker(init_params, queue, m_queue) :
    # print('[INFO] ', *init_params)
    controller = MotionController(*init_params)

    CMD_MAP = {
        'move_pose': controller.move_pose,
        'to_grasp': controller.to_grasp,
        'to_place': controller.to_place,
        'to_release': controller.to_release,
        'to_prepare': controller.to_prepare,
        'set_hand_seq': controller.set_hand_seq,
        'loose': controller.loose,
        'tight': controller.tight,
        'dianzan': controller.dianzan,
        'ok': controller.set_ok,
        'up' : controller.up,
        'down' : controller.down,
        'left' : controller.left,
        'right' : controller.right,
        'forward' : controller.forward,
        'backward' : controller.backward,
        'demo' : controller.demo,
        'finger_demo' : controller.demo_finger,
        'reset' : controller.reset,
    }

    while True:
        try:
            cmd = queue.get()
            if cmd is None:
                break
            cmd_type, params = cmd
            handler = CMD_MAP.get(cmd_type)
            if handler :
                handler(*params)
            else :
                print(f"[{controller.arm_type}: ERROR] 未知命令: {cmd_type}")
            m_queue.put('OK')
            print(f"[{controller.arm_type}: INFO] 已处理命令: {cmd_type}")
            time.sleep(0.1)
        except Exception as e:
            print(f"[{controller.arm_type}: ERROR] 命令处理异常: {e}")
            break


# arm_controller = dict()
# arm_controller['left'] = MotionController(arm_type='left', address='192.168.4.48')
# arm_controller['right'] = MotionController(arm_type='right', address='192.168.4.49')

detector = ObjectDetector()

m_queue = Queue()
l_queue = Queue()
r_queue = Queue()

# q_process = Process(target=detector_worker, args=(d_queue, ))
l_process = Process(target=arm_worker, args=(['left', '192.168.4.48'], l_queue, m_queue))
r_process = Process(target=arm_worker, args=(['right', '192.168.4.49'], r_queue, m_queue))

l_process.start()
r_process.start()

# 初始化观测器
run_time = cfgs.run_time
finger_test = False

if finger_test :
    l_queue.put(('set_hand_param', [[-83.487, 12.132, 206.774, 0.755, 0.247, 0.193]]))
    r_queue.put(('set_hand_param', [[-83.487, 12.132, 206.774, 0.755, 0.247, 0.193]]))


command_LLM = CommandLLM()
speech_recognizor = SpeechRecognizor()
speech_recognizor.run()

while True:
    while speech_recognizor.text_result == "":
        time.sleep(0.8)
    if "退出" in speech_recognizor.text_result or "结束" in speech_recognizor.text_result:
        break
    responese = command_LLM.process_text(speech_recognizor.text_result)
    speech_recognizor.text_result = ""
    
    if responese['task'] == 'null' or responese['task'] is None:
        print('[INFO] 无效指令')

    if responese['task'] == 'exit':
        break

    if responese['part'] == 'both':
        queue = [l_queue, r_queue]
    elif responese['part'] == 'right':
        queue = [r_queue]
    else:
        queue = [l_queue]
    
    action_count = 0

    if responese['task'] not in ['to_grasp', 'demo', 'finger_demo']:
        params = []
        if responese['task'] in ['up', 'down', 'forward', 'backward', 'left', 'right']:
            params = [50]
        for q in queue:
            q.put((responese['task'], params))
            action_count += 1
    else:
        while True:
            targets = None
            targets = detector.capture_and_detect([responese['target']])
            if targets is None:
                print("[ERROR] !!! No targets detected !!!!")
                break
            for target in targets:
                action_count += 1
                pose_result = target['best_pose'].copy()
                pose_result = np.hstack((pose_result[:3], [0.000, 0.183, -1.658, 1]))
                queue = l_queue if target['part'] == 'left' else r_queue
                if finger_test :
                    queue.put(("demo_finger", [pose_result]))
                else:
                    print("[debug] into demo", pose_result, target['type'])
                    queue.put(("demo", [pose_result, target['type']]))
            if responese['task'] == 'to_grasp' or target is None:
                break
            while action_count > 0:
                action_count -= 1
                m_queue.get()
                time.sleep(0.5)
    while action_count > 0:
            action_count -= 1
            m_queue.get()
            time.sleep(0.5)
    

    # print("[debug] end demo", action_count, run_time)
    # while action_count > 0:
    #     print("[debug] wait demo end", action_count)
    #     m_queue.get()
    #     action_count -= 1
    #     time.sleep(1)

l_queue.put(("reset", []))
r_queue.put(("reset", []))
l_queue.put(None)
r_queue.put(None)
l_queue.close()
r_queue.close()
m_queue.close()
l_process.join()
r_process.join()
# speech_recognizor.stop()
# speech_recognizor.pyaudio_instance.terminate()
detector.stop()

exit(0)

while run_time > 0:
    targets = detector.capture_and_detect()
    if targets is None:
        break
    target_num = 0
    for target in targets:
        target_num += 1
        # print(json.dumps(target_result, cls=NumpyEncoder, indent = 2))
        pose_result = target['best_pose'].copy()
        pose_result = np.hstack((pose_result[:3], [0.000, 0.183, -1.658, 1]))
        queue = l_queue if target['part'] == 'left' else r_queue
        if finger_test :
            queue.put(("demo_finger", [pose_result]))
            # arm_controller[part].demo_finger(pose_result)
        else:
            print("[debug] into demo", pose_result, target['type'])
            queue.put(("demo", [pose_result, target['type']]))
            # arm_controller[part].demo((pose_result, type))
        run_time -= 1
        if run_time <= 0:
            break
    print("[debug] end demo", target_num, run_time)
    while target_num > 0:
        print("[debug] wait demo end", target_num)
        m_queue.get()
        target_num -= 1
        time.sleep(1)

exit(0)

while True:
    choice = input("请选择：1. 抓取物品 2. 放置物品 3. 退出程序：")
    if choice == "1":
        detector.captured ^= True
        pose_result = detector.capture_and_detect()
        l_arm_controller.to_grasp(pose_result)

exit(0)


while True :
    choice = input("请选择：1. 抓取物品 2. 放置物品 3. 退出程序：")

    target_pose = detector.get_targets(["cup", "bottle"])

    for i in range(len(target_pose)) :
        print(f"i: {i}, target_pose[i]: {target_pose[i]}")
    pose_choice = int(input(f"请选择目标位置 (0-{len(target_pose)-1}): "))
    if pose_choice < 0 or pose_choice >= len(target_pose) :
        print("选择错误")
    else: 
        pose = target_pose[pose_choice].tolist() + [0, 1.57, 0]
    print(f"已选择 pose: {pose}")

    if choice == "1":
        pose_controller.move_to_pose(pass_pose, type="movej_p")
        pose_controller.move_to_pose(pose, type="movel")
    elif choice == "2":
        pose_controller.move_to_pose(pose)
    elif choice == "3":
        detector.stop()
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

print("[INFO] 正在导入objectDetector依赖库...")
import pyrealsense2 as rs
import numpy as np
import cv2
from GraspnetBaseline.myGraspDemo import MyGraspnet
from ultralytics import YOLO
import threading
import queue
import time
import torch
import json
print("[INFO] objectDetector依赖库导入完成")

# 自定义JSON编码器处理numpy类型
class NumpyEncoder(json.JSONEncoder):
    def default(self, obj):
        if isinstance(obj, (list, tuple, np.ndarray)) and len(obj) <= 6:
            # 把 6D 位姿压成单行
            return '[' + ', '.join(f'{v:.3f}' for v in obj) + ']'
        if isinstance(obj, np.ndarray):
            return obj.tolist()
        if isinstance(obj, np.integer):
            return int(obj)
        if isinstance(obj, np.floating):
            return float(obj)
        return super().default(obj)

class ObjectDetector:
    def __init__(self):
        # 初始化RealSense相机
        print("[Detector: Init] 初始化RealSense相机...")
        self.image_width = 640
        self.image_height = 480
        self.max_depth = 0.45
        self.pipeline = rs.pipeline()
        config = rs.config()
        config.enable_stream(rs.stream.color, 640, 480, rs.format.bgr8, 30)
        config.enable_stream(rs.stream.depth, 640, 480, rs.format.z16, 30)
        self.pipeline.start(config)
        self.align = rs.align(rs.stream.color)

        # 在取流循环里（或初始化后）拿对齐后的内参
        frames          = self.pipeline.wait_for_frames()
        aligned_frames  = self.align.process(frames)
        aligned_depth   = aligned_frames.get_depth_frame()

        # 关键：用对齐后的深度帧 profile 取内参
        self.aligned_depth_intrin = aligned_depth.profile.as_video_stream_profile().get_intrinsics()

        self.depth_intrin = self.pipeline.get_active_profile().get_stream(rs.stream.depth).as_video_stream_profile().get_intrinsics()
        print(f"[Detector: Init] 对齐后，相机内参: {self.aligned_depth_intrin}")

        # 初始化YOLO模型
        print("[Detector: Init] 正在加载YOLO模型...")
        self.model = YOLO("yolov8m.pt")
        print(f"[Detector: Init] torch version: {torch.__version__}")
        print(f"[Detector: Init] CUDA available: {torch.cuda.is_available()}")
        print("[Detector: Init] 加载YOLO模型完成")
        
        print("[Detector: Init] 初始化GraspNet...")
        self.my_graspnet = MyGraspnet(self.max_depth*1000)
        print("[Detector: Init] 初始化GraspNet完成")

        # 线程间通信队列
        print("[Detector: Init] 正在启动线程...")
        self.color_image_queue = queue.Queue(maxsize=1)
        self.depth_frame_queue = queue.Queue(maxsize=1)
        self.detection_result_queue = queue.Queue(maxsize=1)
        
        # 控制线程运行的标志
        self.running = True

        # 判断是否获取过数据
        self._captured = False
        
        # 创建并启动线程
        self.color_image_queue = queue.Queue(maxsize=1)
        self.depth_frame_queue = queue.Queue(maxsize=1)
        self.detection_result_queue = queue.Queue(maxsize=1)
        self.capture_thread = threading.Thread(target=self._capture_frames, daemon=True)
        self.detection_thread = threading.Thread(target=self._detect_objects, daemon=True)
        self.display_thread = threading.Thread(target=self._display_results, daemon=True)

        self.capture_thread.start()
        self.detection_thread.start()
        self.display_thread.start()

        time.sleep(2)
        print("[Detector: Init] 线程启动完毕")

        print("[Detector: Init] ObjectDetector初始化完成")
    
    @property
    def captured(self):
        return self._captured
    
    @captured.setter
    def captured(self, value):
        self._captured = value
        if value:
            print("[Detector: Process] 捕获数据")
            # print(json.dumps(self.get_scene_results(), cls=NumpyEncoder, indent=4))
            # print("[Detector: Process] 识别结果为\n", json.dumps(self.get_targets(["bottle", "cup"]), cls=NumpyEncoder, indent=2))
        else:
            print("[Detector: Process] 数据捕获已重置")
    
    def stop(self):
        print("[Detector: Process] 停止捕获器...")
        self.running = False
        
    def _capture_frames(self):
        while self.running:
            if self.captured:
                time.sleep(0.1)
                continue
            try:
                frames = self.pipeline.wait_for_frames()
                aligned_frames = self.align.process(frames)
                color_frame = aligned_frames.get_color_frame()
                depth_frame = aligned_frames.get_depth_frame()

                if color_frame and depth_frame:
                    # 将最新帧放入队列，替换旧的帧
                    color_image = np.asanyarray(color_frame.get_data())
                    if self.color_image_queue.full():
                        self.color_image_queue.get_nowait()
                    self.color_image_queue.put(color_image.copy())
                    
                    if self.depth_frame_queue.full():
                        self.depth_frame_queue.get_nowait()
                    self.depth_frame_queue.put(depth_frame)
            except Exception as e:
                print(f"捕获帧时出错: {e}")
                break
            time.sleep(0.025)
    
    def _detect_objects(self):
        """线程函数：处理目标检测"""
        while self.running:
            if self.captured:
                time.sleep(0.1)
                continue
            try:
                # 从队列获取最新帧
                color_image = self.color_image_queue.get(timeout=20)
                depth_frame = self.depth_frame_queue.get(timeout=20)
                
                # 执行目标检测
                results = self.model(color_image, verbose=False)

                detection_result = []

                image_record = {
                    "color_image": color_image.copy(), 
                    "depth_image": np.asarray(depth_frame.get_data()).copy(),
                }
                
                # 处理检测结果
                for result in results[0].boxes:
                    box = result.xyxy[0].cpu().numpy().astype(int)
                    confidence = float(result.conf.cpu().numpy().item())
                    class_id = int(result.cls.cpu().numpy().item())
                    label = self.model.names[class_id]

                    if confidence > 0.5:
                        startX, startY, endX, endY = box
                        centerX, centerY = (startX + endX) // 2, (startY + endY) // 2
                        depth = depth_frame.get_distance(centerX, centerY)

                        while depth <=0.0 and centerY < endY:
                            centerY += 10
                            if centerY >= endY:
                                break
                            depth = depth_frame.get_distance(centerX, centerY)
                        if centerY > endY :
                            continue
                            

                        point = rs.rs2_deproject_pixel_to_point(self.aligned_depth_intrin, [centerX, centerY], depth)

                        part = 'left' if point[0] < 0 else 'right'  # 根据点的x坐标判断左右手
                        
                        area = (endX - startX) * (endY - startY)
                        if area > 35000:
                            type = 'big'
                        elif area > 10000:
                            type = 'median'
                        else:
                            type = 'small'
                        
                        # 将检测结果添加到列表中
                        detection_result.append({
                            "class": label,
                            "confidence": confidence,
                            "bbox": box.tolist(),
                            "center": np.array(point)*1000, # 返回中心坐标，单位毫米
                            "depth": depth,  # 深度值
                            "part" : part, 
                            "type" : type,
                        })

                        # 绘制边界框和文本
                        cv2.rectangle(color_image, (startX, startY), (endX, endY), (0, 255, 0), 2)
                        text = f"{label} ({confidence:.2f}), Depth: {depth:.2f}m" if depth > 0 else f"{label} ({confidence:.2f}), Depth: N/A"
                        cv2.putText(color_image, text, (startX, startY - 10), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 0), 2)
                
                # 将结果放入队列
                if self.detection_result_queue.full():
                    self.detection_result_queue.get_nowait()
                
                image_record.update({"display_image": color_image})
                self.detection_result_queue.put((image_record, detection_result))
                
            except Exception as e:
                print(f"目标检测超时退出")
                break
            time.sleep(0.025)
    
    def _display_results(self):
        """线程函数：显示结果"""
        while self.running:

            # 按钮选项
            key = cv2.waitKey(1)
            if key == 27:
                self.running = False
                break
            # if key == ord('\n') or key == ord('\r') or key == ord(' '):  # 检测到回车键或空格键
            #     self.captured ^= True
            #     self.get_targets(["bottle", "cup"])

            if self.captured:
                time.sleep(0.1)
                continue

            try:
                # 从队列获取最新结果
                image_record, _ = self.detection_result_queue.get(timeout=20)
                
                color_image = image_record["display_image"]
                # 显示彩色图像
                cv2.imshow('RealSense Color Image with Detection', color_image)

            except Exception as e:
                print(f"显示结果超时退出")
                break
            time.sleep(0.025)
        cv2.destroyAllWindows()

    def get_scene_results(self):
        return self.detection_result_queue.get(timeout=20)[1]
    
    def get_targets(self, target_name_list):
        image_record, detections = self.detection_result_queue.get(timeout=20)
        self.captured = True
        # print(json.dumps(detections, cls=NumpyEncoder, indent=2))
        if detections is None:
            return []
        targets = []
        color_image = image_record["color_image"]
        depth_image = image_record["depth_image"]
        detections = sorted(detections, key=lambda x: x["center"][0])
        for item in detections:
            # and item['center'][0] > -150 and item['depth'] > 0.3
            if item["class"] in target_name_list and item["depth"] < self.max_depth :
                item["bbox"] = self.__offset_bbox(item["bbox"])
                self.my_graspnet.set_workspace_mask(self.__bbox_to_mask(item["bbox"]))
                self.my_graspnet.get_predict(color_image, depth_image)
                # item["grasp_results"] = 
                item["pose"] = self.my_graspnet.pose_result
                closest_pose = self.find_closest_pose(item["pose"], item["center"])
                closest_pose[1] = min(closest_pose[1], item['center'][1])
                item["best_pose"] = closest_pose
                targets.append(item)
                print(f"[Detector: Process] 检测到目标: ")
                print(json.dumps(item, cls=NumpyEncoder, indent=2))
                
        return targets
    
    def find_closest_pose(self, pose_list, center):
        coords = np.array([p[:3] for p in pose_list])
        idx = np.argmin(np.linalg.norm(coords - center[:3], axis=1))
        return pose_list[idx]
    
        # print('coords (shape={}):\n'.format(coords.shape), coords)
        # c = np.asarray(center[:3])
        # print('center:', c)
        # # 3) 差值
        # diff = coords - c
        # print('diff:\n', diff)
        # # 4) 欧氏距离
        # dist = np.linalg.norm(diff, axis=1)
        # print('dist:\n', dist)
        # # 5) 最近索引
        # idx = np.argmin(dist)
        # print('closest index:', idx)
        idx = np.argmin(np.linalg.norm(coords - center[:3], axis=1))
        return pose_list[idx]

    def capture_and_detect(self, target_list):
        # self.captured = True
        if target_list[0] is None or len(target_list) == 0:
            target_list = ["bottle", "cup"]
        print(target_list)
        targets = self.get_targets(target_list)
        self.captured = False
        if len(targets) == 0: return None
        if len(targets) > 1:
            targets = sorted(targets, key=lambda x: x["best_pose"][0])
            return [targets[0], targets[-1]]
        return [targets[0]]
    
    def __offset_bbox(self, bbox):
        return [
            min(bbox[0] + 10, self.image_width), min(bbox[1] + 3, self.image_height),
            max(0, bbox[2] - 10), max(0, bbox[3] - 3)
        ]

    def __bbox_to_mask(self, bbox):
        mask = np.zeros((self.image_height, self.image_width), dtype=bool)
        x1, y1, x_max, y_max = map(int, bbox)
        mask[y1:y_max, x1:x_max] = True
        return mask
    def __del__(self):
        self.running = False
        self.capture_thread.join()
        self.detection_thread.join()
        self.display_thread.join()
        self.pipeline.stop()
        print("Detector destroyed")

if __name__ == "__main__":
    detector = ObjectDetector()
    # print(f"torch version: {torch.__version__}")
    # print(f"CUDA available: {torch.cuda.is_available()}")
    # time.sleep(5)
    while True:
        key = input()
        if 'q' in key:
            break
        if key==ord('\n') or key==ord('\r'):
            print(detector.get_scene_results())
            print(detector.get_targets(["bottle", "cup"]))

    detector.stop()
    
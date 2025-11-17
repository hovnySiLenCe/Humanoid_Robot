import pyrealsense2 as rs
import numpy as np
import json
import cv2
import socket

pipeline = rs.pipeline()
config = rs.config()
config.enable_stream(rs.stream.color, 640, 480, rs.format.bgr8, 30)
pipeline.start(config)
server_address = '192.168.33.80'
port = 8080

def collect_data(image_save_path="./HandEyeCalibrate/data/"):
    count = 28
    global server_address, port

    client_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    client_socket.connect((server_address, port))
    print(f"已连接到服务器: {server_address} 在端口 {port}")

    while True:
        frames = pipeline.wait_for_frames()
        color_frame = frames.get_color_frame()
        if not color_frame:
            continue

        color_image = np.asanyarray(color_frame.get_data())
        
        cv2.namedWindow('Camera Feed', flags=cv2.WINDOW_NORMAL | cv2.WINDOW_KEEPRATIO | cv2.WINDOW_GUI_EXPANDED)
        cv2.imshow("Camera Feed", color_image)

        k = cv2.waitKey(1) & 0xFF
        if k == ord('s'):  # Press 's' to save the image and pose
            print(f"Collecting data for image {count}...")
            client_socket.sendall(b'{"command":"get_current_arm_state"}\n')
            pose = None
            while True:
                response_set = client_socket.recv(1024).decode('utf-8').strip().split('\n')
                print(f"Received response: {response_set}")
                flg = False
                for response in response_set:
                    response = json.loads(response)
                    if 'arm_state' in response:
                        arm_state = response.get('arm_state', None)
                        pose = arm_state['pose']
                        flg = True
                        break
                if flg:
                    break
            print(f"Robot arm pose: {pose}")

            with open(f'{image_save_path}/poses.txt', 'a+') as f:
                pose_str = ','.join(map(str, pose))
                f.write(f'{pose_str}\n')

            cv2.imwrite(f'{image_save_path}image_{count}.jpg', color_image)
            count += 1
    
if __name__ == "__main__":
    collect_data()
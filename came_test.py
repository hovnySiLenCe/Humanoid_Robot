import cv2
import time

print("open")
# 创建视频捕获对象
cap = cv2.VideoCapture('/dev/video0', cv2.CAP_V4L2)
print("open success")

# 设置格式和分辨率
cap.set(cv2.CAP_PROP_FOURCC, cv2.VideoWriter_fourcc('M','J','P','G'))
cap.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)  # 设置宽度为1920
cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)  # 设置高度为1080

# 等待摄像头初始化
time.sleep(2.0)

print("开始捕捉视频，按 ESC 退出...")

while True:
    # 读取摄像头帧
    ret, frame = cap.read()
    
    # 如果成功读取帧
    if ret:
        # 显示帧
        cv2.imshow('Camera', frame)
        
        # 按'q'键退出
        if cv2.waitKey(1) & 0xFF == 27:
            break
    else:
        print("无法读取摄像头画面")
        break

# 释放摄像头资源
cap.release()
# 关闭所有OpenCV窗口
cv2.destroyAllWindows()
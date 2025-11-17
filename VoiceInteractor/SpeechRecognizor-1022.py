# -*- coding:utf-8 -*-
import websocket
import datetime
import hashlib
import base64
import hmac
import json
from urllib.parse import urlencode
import time
import ssl
from wsgiref.handlers import format_date_time
from datetime import datetime
from time import mktime
import threading
import pyaudio
from pynput import keyboard
import numpy as np

class SpeechRecognizor:
    """语音识别控制器"""
    
    # 状态常量
    STATUS_FIRST_FRAME = 0
    STATUS_CONTINUE_FRAME = 1
    STATUS_LAST_FRAME = 2

    def __init__(self):

        app_id='fb617cfb'
        api_secret='YTk3NDI3YzdhMjA4MWNjZjYwZDRhMDBi'
        api_key='7c28b66af99333260c9e561d2ad3f382'

        """初始化识别器"""
        self.app_id = app_id
        self.api_key = api_key
        self.api_secret = api_secret
        
        self.ws_connection = None
        self.audio_stream = None
        self.pyaudio_instance = None
        self.is_recording = False
        self.is_running = True
        self.full_result = ""

        self.CommonArgs = {"app_id": self.app_id}
        self.BusinessArgs = {
            "domain": "iat", 
            "language": "zh_cn", 
            "accent": "mandarin", 
            "vinfo": 1,
            "vad_eos": 1000,
            #"dwa": "wpgs",

        }
        

        self.duration_ms = 80
        self.sample_rate = 16000
        self.sample_format = pyaudio.paInt16
        self.channels = 1
        self.chunk_size = int(self.sample_rate * self.duration_ms / 1000)

        self.text_result = ""

    def create_ws_url(self):
        """生成WebSocket连接URL"""
        base_url = 'wss://ws-api.xfyun.cn/v2/iat'
        now = datetime.now()
        date = format_date_time(mktime(now.timetuple()))

        signature_origin = f"host: ws-api.xfyun.cn\ndate: {date}\nGET /v2/iat HTTP/1.1"
        signature_sha = hmac.new(
            self.api_secret.encode('utf-8'),
            signature_origin.encode('utf-8'),
            digestmod=hashlib.sha256
        ).digest()
        signature_sha = base64.b64encode(signature_sha).decode('utf-8')

        authorization_origin = f'api_key="{self.api_key}", algorithm="hmac-sha256", headers="host date request-line", signature="{signature_sha}"'
        authorization = base64.b64encode(authorization_origin.encode('utf-8')).decode('utf-8')
        
        return f"{base_url}?{urlencode({'authorization': authorization, 'date': date, 'host': 'ws-api.xfyun.cn'})}"

    def on_message(self, ws, message):
        print("接收到消息")
        """处理接收到的消息"""
        try:
            msg = json.loads(message)
            if msg["code"] != 0:
                print(f"\n错误: {msg['message']} (code: {msg['code']})")
                return

            data = msg["data"]["result"]["ws"]
            current_text = "".join(w["w"] for item in data for w in item["cw"])
            
            if msg["data"]["result"]["ls"]:  # 最终结果
                self.full_result += current_text
                print(f"\n[Recognizor] 最终结果: {self.full_result}")
                self.text_result = self.full_result
                self.full_result = ""
            else:  # 中间结果
                self.full_result += current_text
                # print(f"\n                                             ")
                print(f"\n[Recognizor] 实时结果: {self.full_result}", end="", flush=True)
                
        except Exception as e:
            print(f"\n[Recognizor] 消息解析异常: {e}")

    def on_error(self, ws, error):
        """处理错误"""
        print(f"\n[Recognizor: Error] WebSocket错误: {error}")

    def on_close(self, ws, *args):
        """连接关闭处理"""
        print("\n[Recognizor] 连接已关闭")
        # self.is_running = False

    def on_open(self, ws):
        """连接建立后启动键盘监听"""
        self.pyaudio_instance = pyaudio.PyAudio()
        
        self.audio_stream = self.pyaudio_instance.open(
            format=self.sample_format,
            channels=self.channels,
            rate=self.sample_rate,
            input=True,
            frames_per_buffer=self.chunk_size,
            # start=False,  # 初始不启动流
        )
        def on_press(key):
            print(f"\n[Recognizor] 按下键: {key}")  # 打印按键
            """按键回调函数"""
            if key in [keyboard.Key.space, keyboard.Key.enter]:  # 空格或回车
                if not self.is_recording:
                    self.start_recording(ws)
                else:
                    self.stop_recording()
                time.sleep(0.3)  # 防抖延迟

        def keyboard_listener(): 
            """键盘监听线程"""
            print("[Recognizor] 准备就绪，按空格并回车开始录音...")
            while True:
                if not self.is_running:
                    break
                key = input("")
                if key.lower() == 'q':
                    self.is_running = False
                    break
                if key in (' ', '\r', '\n'):
                    if not self.is_recording:
                        self.start_recording(self.ws_connection)
                    else:
                        self.stop_recording()
                time.sleep(0.3)  # 防止过快循环
            # with keyboard.Listener(on_press=on_press) as listener:
            #     while self.is_running:
            #         time.sleep(0.1)
            #     listener.stop()

        threading.Thread(target=keyboard_listener, daemon=True).start()

    def start_recording(self, ws):
        # """开始录音"""
        # self.is_recording = True
        # self.pyaudio_instance = pyaudio.PyAudio()
        # self.audio_stream = self.pyaudio_instance.open(
        #     format=self.sample_format,
        #     channels=self.channels,
        #     rate=self.sample_rate,
        #     input=True,
        #     frames_per_buffer=self.chunk_size
        # )
        self.is_recording = True
        # self.audio_stream.start_stream()
        # print("\n[Recognizor] 设备开启中，请稍等...")
        print("[Recognizor] 录音中... (按回车停止)")
        time.sleep(0.3)
        threading.Thread(target=self.send_audio_data, args=(ws,), daemon=True).start()

    def stop_recording(self):
        """停止录音"""
        self.is_recording = False
        time.sleep(0.3)
        # print("\n[Recognizor] 录音结束，等待下次开始")
        
        # if self.audio_stream:
            # self.audio_stream.stop_stream()
            # self.audio_stream.close()
        # if self.pyaudio_instance:
        #     self.pyaudio_instance.terminate()
        # time.sleep(0.3)
        print("\n[Recognizor] 录音结束，等待下次开始")

    def _is_voice_by_energy(self, audio_data, threshold=0):
        """基于能量检测的简单VAD"""
        audio_np = np.frombuffer(audio_data, dtype=np.int16).astype(np.float32)
        mean_value = np.mean(np.abs(audio_np))
        energy = np.sqrt(mean_value)
        # print(f"max = {np.max(audio_np)}, min = {np.min(audio_np)}, energy = {energy}")
        return energy > threshold

    def send_audio_data(self, ws):
        status = self.STATUS_FIRST_FRAME
        """发送音频数据"""
        try:
            while self.is_recording:
                audio_data = self.audio_stream.read(self.chunk_size, exception_on_overflow=False)

                if not self._is_voice_by_energy(audio_data):
                    time.sleep(0.08)
                    continue

                # print("[Recognizor] 有效声音段...")
                if status == self.STATUS_FIRST_FRAME:
                    frame = {
                        "common": self.CommonArgs,
                        "business": self.BusinessArgs,
                        "data": {
                            "status": 0,
                            "format": "audio/L16;rate=16000",
                            "audio": base64.b64encode(audio_data).decode('utf-8'),
                            "encoding": "raw"
                        }
                    }
                    status = self.STATUS_CONTINUE_FRAME
                    print("已发送开始帧")
                else:
                    frame = {
                        "data": {
                            "status": 1,
                            "format": "audio/L16;rate=16000",
                            "audio": base64.b64encode(audio_data).decode('utf-8'),
                            "encoding": "raw"
                        }
                    }
                    # print("已发送中间真")
                ws.send(json.dumps(frame))
                time.sleep(0.08)
        except Exception as e:
            print(f"\n[Recognizor] 录音异常: {e}")
        finally:
            # 最后末尾发送结束标志
            ws.send(json.dumps({
                "data": {
                    "status": self.STATUS_LAST_FRAME,
                    "format": "audio/L16;rate=16000",
                    "audio": "",
                    "encoding": "raw"
                }
            }))
            print("[Recognizor] 已发送结束帧")
    def _start_heartbeat(self):
        """启动心跳线程"""
        def heartbeat():
            while self.is_running:
                try:
                    self.ws_connection.send(json.dumps({
                        "data": {
                            "status": 3,  # 心跳状态码
                            "format": "audio/L16;rate=16000",
                            "audio": "",
                            "encoding": "raw"
                        }
                    }))
                    time.sleep(5)
                except:
                    break

        threading.Thread(target=heartbeat, daemon=True).start()
    
    def initialize_connection(self):
        """初始化WebSocket连接"""
        # 关闭旧连接
        if hasattr(self, 'ws_connection'):
            try:
                self.ws_connection.close()
            except:
                pass
        
        # 创建新连接
        self.ws_connection = websocket.WebSocketApp(
            self.create_ws_url(),
            on_message=self.on_message,
            on_error=self.on_error,
            on_close=self.on_close
        )
        
        # 启动新线程
        self.ws_thread = threading.Thread(
            target=self.ws_connection.run_forever,
            kwargs={'sslopt': {"cert_reqs": ssl.CERT_NONE}}
        )
        self.ws_thread.start()

    def run(self):
        """启动语音识别服务"""
        websocket.enableTrace(False)
        self.ws_connection = websocket.WebSocketApp(
            self.create_ws_url(),
            on_message=self.on_message,
            on_error=self.on_error,
            on_close=self.on_close,
            on_open=self.on_open
        )
        
        # 启动时添加
        # self._start_heartbeat()
        def ws_thread_func():
            self.ws_connection.run_forever(sslopt={"cert_reqs": ssl.CERT_NONE})
        # self.ws_connection.run_forever(sslopt={"cert_reqs": ssl.CERT_NONE})
        self.ws_thread = threading.Thread(target=ws_thread_func, daemon=True)
        self.ws_thread.start()
        print("[Recognizor] WebSocket服务已启动")
        

    def stop(self):
        if self.ws_connection:
            self.ws_connection.close()
            pass
        if self.ws_thread:
            self.ws_thread.join(timeout=1)
        print("[Recognizor] WebSocket服务已停止")

if __name__ == "__main__":
    # 替换为你的实际API信息
    recognizer = SpeechRecognizor(
        # app_id='fb617cfb',
        # api_secret='YTk3NDI3YzdhMjA4MWNjZjYwZDRhMDBi',
        # api_key='7c28b66af99333260c9e561d2ad3f382'
    )
    recognizer.run()
    while True:
        print("请输入指令:")
        time.sleep(3)
        # command = input()
        # print(f"你输入的指令是: {command}")
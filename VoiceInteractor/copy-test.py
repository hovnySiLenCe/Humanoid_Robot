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
from pynput import keyboard
import numpy as np
import sounddevice as sd  # 替换 pyaudio

class SpeechRecognizor:
    """语音识别控制器（使用 sounddevice 替代 pyaudio）"""
    
    # 状态常量（保持不变）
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
            "vad_eos": 10000,
            #"dwa": "wpgs",

        }
        
        # 修改音频参数（适配 sounddevice）
        self.duration_ms = 40
        self.sample_rate = 16000
        self.channels = 1
        self.chunk_size = int(self.sample_rate * self.duration_ms / 1000)
        
        # 替换 pyaudio 相关变量
        self.audio_stream = None
        self.is_recording = False
        self.is_running = True
        self.full_result = ""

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
                print(f"\r                                             ")
                print(f"\r[Recognizor] 实时结果: {self.full_result}", end="", flush=True)
                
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
        """连接建立后启动键盘监听（使用 sounddevice）"""
        # 打印可用设备（调试用）
        # print("可用音频输入设备：")
        # print(sd.query_devices())
        
        # 设置默认设备为 PulseAudio
        sd.default.device = 'pulse'
        sd.default.samplerate = self.sample_rate
        sd.default.channels = self.channels
        sd.default.dtype = 'int16'  # 对应 pyaudio.paInt16

        def on_press(key):
            print(f"\n[Recognizor] 按下键: {key}")  # 打印按键
            """按键回调函数"""
            if key == keyboard.Key.space:  # 空格
                if not self.is_recording:
                    self.start_recording(ws)
                else:
                    self.stop_recording()
                time.sleep(0.3)  # 防抖延迟

        def keyboard_listener():
            """键盘监听线程"""
            print("[Recognizor] 准备就绪，按空格或回车开始录音...")
            with keyboard.Listener(on_press=on_press) as listener:
                while self.is_running:
                    time.sleep(0.1)
                listener.stop()

        threading.Thread(target=keyboard_listener, daemon=True).start()

    def start_recording(self, ws):
        """开始录音（使用 sounddevice 的 InputStream）"""
        self.is_recording = True
        print("[Recognizor] 录音中... (按空格或回车停止)")
        
        # 启动音频流和发送线程
        self.audio_stream = sd.InputStream(
            samplerate=self.sample_rate,
            blocksize=self.chunk_size,
            dtype='int16',
            channels=self.channels,
            callback=self.audio_callback
        )
        print("[Recognizor] 正在启动音频流...")
        self.audio_stream.start()
        print("[Recognizor] 音频流已启动")
        
        threading.Thread(target=self.send_audio_data, args=(ws,), daemon=True).start()

    def audio_callback(self, indata, frames, time, status):
        print("[Recognizor] 音频回调触发，处理音频数据...")
        """sounddevice 的实时音频回调（用于 VAD 检测）"""
        if status:
            print(f"音频流状态: {status}")
        self.last_audio_data = indata.tobytes()  # 存储最新音频块

    def _is_voice_by_energy(self, audio_data, threshold=0):
        """VAD 检测（适配 sounddevice 的 numpy 数组）"""
        audio_np = np.frombuffer(audio_data, dtype=np.int16)
        energy = np.sqrt(np.mean(audio_np**2))
        # print(f"max = {np.max(audio_np)}, min = {np.min(audio_np)}, energy = {energy}")
        return energy > threshold

    def send_audio_data(self, ws):
        """发送音频数据（逻辑不变，适配 sounddevice）"""
        status = self.STATUS_FIRST_FRAME
        try:
            while self.is_recording:
                # 使用回调中存储的最新音频数据
                audio_data = getattr(self, 'last_audio_data', b'')
                
                if not self._is_voice_by_energy(audio_data):
                    time.sleep(0.08)
                    continue

                # 构造数据帧（与原逻辑一致）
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
                else:
                    frame = {
                        "data": {
                            "status": 1,
                            "format": "audio/L16;rate=16000",
                            "audio": base64.b64encode(audio_data).decode('utf-8'),
                            "encoding": "raw"
                        }
                    }
                ws.send(json.dumps(frame))
                time.sleep(0.08)
        finally:
            # 发送结束帧（与原逻辑一致）
            ws.send(json.dumps({
                "data": {
                    "status": self.STATUS_LAST_FRAME,
                    "format": "audio/L16;rate=16000",
                    "audio": "",
                    "encoding": "raw"
                }
            }))

    def stop_recording(self):
        """停止录音（适配 sounddevice）"""
        self.is_recording = False
        if self.audio_stream:
            self.audio_stream.stop()
            self.audio_stream.close()
        print("\n[Recognizor] 录音结束，等待下次开始")
            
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
                    time.sleep(30)  # 每30秒发送一次
                except:
                    break

        threading.Thread(target=heartbeat, daemon=True).start()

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
        self._start_heartbeat()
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
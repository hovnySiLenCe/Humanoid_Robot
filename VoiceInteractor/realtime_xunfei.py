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
import _thread as thread
import pyaudio
import signal
import sys

# 状态常量
STATUS_FIRST_FRAME = 0
STATUS_CONTINUE_FRAME = 1
STATUS_LAST_FRAME = 2

# 全局变量
full_result = ""
ws_connection = None
stream = None
p = None
is_running = True

class Ws_Param(object):
    def __init__(self, APPID, APIKey, APISecret):
        self.APPID = APPID
        self.APIKey = APIKey
        self.APISecret = APISecret
        
        self.CommonArgs = {"app_id": self.APPID}
        self.BusinessArgs = {
            "domain": "iat", 
            "language": "zh_cn", 
            "accent": "mandarin", 
            "vinfo": 1,
            "vad_eos": 10000
        }

    def create_url(self):
        url = 'wss://ws-api.xfyun.cn/v2/iat'
        now = datetime.now()
        date = format_date_time(mktime(now.timetuple()))

        signature_origin = "host: " + "ws-api.xfyun.cn" + "\n"
        signature_origin += "date: " + date + "\n"
        signature_origin += "GET " + "/v2/iat " + "HTTP/1.1"
        
        signature_sha = hmac.new(
            self.APISecret.encode('utf-8'), 
            signature_origin.encode('utf-8'),
            digestmod=hashlib.sha256
        ).digest()
        signature_sha = base64.b64encode(signature_sha).decode(encoding='utf-8')

        authorization_origin = 'api_key="%s", algorithm="%s", headers="%s", signature="%s"' % (
            self.APIKey, "hmac-sha256", "host date request-line", signature_sha)
        authorization = base64.b64encode(authorization_origin.encode('utf-8')).decode(encoding='utf-8')
        
        v = {
            "authorization": authorization,
            "date": date,
            "host": "ws-api.xfyun.cn"
        }
        
        url = url + '?' + urlencode(v)
        return url

def on_message(ws, message):
    global full_result
    global is_running
    try:
        msg = json.loads(message)
        code = msg["code"]
        sid = msg["sid"]
        
        # print(json.dumps(msg, indent=2, ensure_ascii=False))

        if code != 0:
            errMsg = msg["message"]
            print("\n错误: %s (code: %s)" % (errMsg, code))
        else:
            data = msg["data"]["result"]["ws"]
            result = ""
            for i in data:
                for w in i["cw"]:
                    result += w["w"]
            if "退出" in result:
                is_running = False
            if msg["data"]["result"]["ls"]:
                full_result += result
                print("\n最终结果:", full_result)
                full_result = ""
            else:
                full_result += result
                print("\n实时结果:", result, end="", flush=True)
                
    except Exception as e:
        print("\n解析消息异常:", e)

def on_error(ws, error):
    print("\n### 错误:", error)

def on_close(ws, *args):
    print("\n### 连接已关闭 ###")
    global is_running
    is_running = False

def on_open(ws):
    def run(*args):
        global stream, p, is_running
        
        DESIRED_DURATION_MS = 40
        FORMAT = pyaudio.paInt16
        CHANNELS = 1
        RATE = 16000
        CHUNK = int(RATE * DESIRED_DURATION_MS / 1000)
        
        p = pyaudio.PyAudio()
        stream = p.open(
            format=FORMAT,
            channels=CHANNELS,
            rate=RATE,
            input=True,
            frames_per_buffer=CHUNK
        )
        
        print("\n开始录音, 按Ctrl+C停止...")
        status = STATUS_FIRST_FRAME
        
        try:
            while is_running:
                buf = stream.read(CHUNK, exception_on_overflow=False)
                
                if status == STATUS_FIRST_FRAME:
                    d = {
                        "common": wsParam.CommonArgs,
                        "business": wsParam.BusinessArgs,
                        "data": {
                            "status": 0,
                            "format": "audio/L16;rate=16000",
                            "audio": str(base64.b64encode(buf), 'utf-8'),
                            "encoding": "raw"
                        }
                    }
                    ws.send(json.dumps(d))
                    status = STATUS_CONTINUE_FRAME
                else:
                    d = {
                        "data": {
                            "status": 1,
                            "format": "audio/L16;rate=16000",
                            "audio": str(base64.b64encode(buf), 'utf-8'),
                            "encoding": "raw"
                        }
                    }
                    ws.send(json.dumps(d))
                
                time.sleep(0.04)  # 适当延迟，避免发送过快
                
        except Exception as e:
            print("\n录音异常:", e)
        finally:
            # 发送结束帧
            d = {
                "data": {
                    "status": 2,
                    "format": "audio/L16;rate=16000",
                    "audio": "",
                    "encoding": "raw"
                }
            }
            ws.send(json.dumps(d))
            
            if stream:
                stream.stop_stream()
                stream.close()
            if p:
                p.terminate()
            
            # 延迟一下确保消息发送完成
            time.sleep(0.5)
            ws.close()

    thread.start_new_thread(run, ())

def signal_handler(sig, frame):
    print("\n接收到Ctrl+C，正在停止...")
    global is_running, ws_connection
    is_running = False
    
    if ws_connection:
        ws_connection.close()
    
    sys.exit(0)

if __name__ == "__main__":
    # 替换为你的实际APPID、APIKey和APISecret
    wsParam = Ws_Param(
        APPID='fb617cfb',
        APISecret='YTk3NDI3YzdhMjA4MWNjZjYwZDRhMDBi',
        APIKey='7c28b66af99333260c9e561d2ad3f382'
    )
    
    # 设置信号处理
    signal.signal(signal.SIGINT, signal_handler)
    
    websocket.enableTrace(False)
    wsUrl = wsParam.create_url()
    
    print("连接语音识别服务...")
    ws_connection = websocket.WebSocketApp(
        wsUrl,
        on_message=on_message,
        on_error=on_error,
        on_close=on_close,
        on_open=on_open
    )
    
    try:
        ws_connection.run_forever(sslopt={"cert_reqs": ssl.CERT_NONE})
    except KeyboardInterrupt:
        print("\n程序终止")
    finally:
        print("清理完成")
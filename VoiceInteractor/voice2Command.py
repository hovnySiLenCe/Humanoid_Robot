import speech_recognition as sr
import json
import os
import requests
from typing import Dict, Any, Optional, List, Union
from openai import OpenAI
import pyttsx3 as tts

class Voice2Command:
    """
    语音识别并转换为机器人抓取命令的类
    功能：
    1. 调用系统麦克风进行语音识别
    2. 使用LLM理解用户语音指令
    3. 以JSON格式输出用户意图，包含抓取对象、抓取方式和目的地等参数
    """
    
    def __init__(self, llm_api_key: str, llm_api_url: Optional[str] = None):
        """
        初始化Voice2Command类
        
        Args:
            llm_api_key: LLM API的密钥
            llm_api_url: LLM API的URL，如果为None则使用默认URL
        """
        self.llm_api_key = llm_api_key
        self.llm_api_url = llm_api_url

        self.client = OpenAI(
            # defaults to os.environ.get("OPENAI_API_KEY")
            api_key=llm_api_key,#这里放你的API
            base_url=llm_api_url
            # base_url="https://api.chatanywhere.org/v1"
        )

        self.recognizer = sr.Recognizer()

        self.speaker = tts.init()
        
        # 设置识别器参数
        self.recognizer.energy_threshold = 300  # 麦克风能量阈值
        self.recognizer.dynamic_energy_threshold = True
        self.recognizer.pause_threshold = 0.8  # 停顿阈值

        self.system_prompt = f"""
            你是一个专门解析机器人控制指令的助手，要求从提供的语音指令中提取机器人控制任务的关键信息，并以JSON格式返回：

            请提取以下信息，使用英文输出，若信息没有提供则返回null：
            1. part: 选择需要控制的机器人手臂，可选值有left、right和both，若干没有提及则返回left
            2. task: 从以下动作中选择
                'to_grasp': 抓取某个目标
                'to_place': 放置某个目标
                'to_release': 释放目标
                'loose': 松开手
                'tight': 紧握目标
                'up' : 机械臂上移
                'down' : 机械臂下移
                'left' : 机械臂左移
                'right' : 机械臂右移
                'forward' : 机械臂前移
                'backward' : 机械臂后移
                'demo' : 使用正常的抓取动作演示机械臂
                'finger_demo' : 使用手指演示机械臂的抓取动作
                'reset' : 机器人复位
            3. target: 需要抓取的物体英文名称，如果没有提到则返回None
            

            仅返回JSON格式的结果，不要包含其他文本。
        """

        # 无效    
        """
            你是一个专门解析机器人抓取指令的助手，要求从提供的语音指令中提取机器人抓取任务的关键信息，并以JSON格式返回：

            请提取以下信息，使用英文输出，若信息没有提供则返回null：
            1. target: 需要抓取的物体英文名称
            2. task: up, down, move, select
            3. color: 需要被抓去物体的颜色
            3. destination: 如果物体需要被移动，则输出移动到的位置

            仅返回JSON格式的结果，不要包含其他文本。
        """
        self.messages = [{"role": "system", "content": self.system_prompt}]
        
    def listen_microphone(self, timeout: int = 5, phrase_time_limit: int = 5) -> Optional[str]:
        """
        从麦克风获取语音并转换为文本
        
        Args:
            timeout: 等待语音输入的超时时间（秒）
            phrase_time_limit: 单次语音输入的最大时长（秒）
            
        Returns:
            识别出的文本，如果识别失败则返回None
        """
        try:
            self.speaker.say('独断万古荒天帝, 唯负罪州火桑女')
            self.speaker.runAndWait()
            print("请说话...")
            with sr.Microphone() as source:
                print("正在调整麦克风噪音阈值...")
                self.recognizer.adjust_for_ambient_noise(source, duration=1)
                print("请说出指令...")
                audio = self.recognizer.listen(source, timeout=timeout, phrase_time_limit=phrase_time_limit)
                print(audio)
                print("正在识别语音...")
                text = self.recognizer.recognize_sphinx(audio, language="zh-CN")
                print(f"识别结果: {text}")
                return text
        except sr.WaitTimeoutError:
            print("等待超时，未检测到语音输入")
        except sr.UnknownValueError:
            print("无法识别语音内容")
        except sr.RequestError as e:
            print(f"无法连接到语音识别服务: {e}")
        except Exception as e:
            print(f"发生错误: {e}")
        return None
    
    def process_with_llm(self, text: str) -> Optional[Dict[str, Any]]:
        """
        使用LLM处理识别出的文本，提取用户意图
        
        Args:
            text: 识别出的语音文本
            
        Returns:
            包含用户意图的字典，如果处理失败则返回None
        """
        try:
            ###
            # 调用LLM API
            """
            headers = {
                "Content-Type": "application/json",
                "Authorization": f"Bearer {self.llm_api_key}"
            }
            
            payload = {
                "model": "gpt-3.5-turbo",
                "messages": [
                    {"role": "system", "content": "你是一个专门解析机器人抓取指令的助手，只输出JSON格式的结果。"},
                    {"role": "user", "content": prompt}
                ],
                "temperature": 0.1
            }
            
            response = requests.post(self.llm_api_url, headers=headers, json=payload)
            response.raise_for_status()
            
            # 解析LLM返回的结果
            result = response.json()
            content = result.get("choices", [{}])[0].get("message", {}).get("content", "")
            """

            user_input = "语音输入：" + text
            self.messages.append({"role": "user", "content": user_input})

            print(f"用户输入的指令: {user_input}")

            #将用户输入作为用户prompt传入
            completion = self.client.chat.completions.create(
                model="gpt-3.5-turbo",
                messages = self.messages,
                max_tokens = 1000,
                temperature = 0.1,
            )

            completion_content = completion.choices[0].message.content
            
            self.messages.append({"role": "assistant", "content": completion_content})
            # 输出LLM的回复
            print(f"GPT-3.5的回复: {completion_content}")

            # 从返回内容中提取JSON
            try:
                # 尝试直接解析整个内容
                command_json = json.loads(completion_content)
            except json.JSONDecodeError:
                # 如果直接解析失败，尝试从文本中提取JSON部分
                import re
                json_match = re.search(r'\{[\s\S]*\}', [{"role": "user", "content": user_input}])
                if json_match:
                    try:
                        command_json = json.loads(json_match.group(0))
                    except json.JSONDecodeError:
                        print("无法从LLM响应中提取有效的JSON")
                        return None
                else:
                    print("LLM响应中未找到JSON格式内容")
                    return None
            
            return command_json
            
        except requests.exceptions.RequestException as e:
            print(f"API请求错误: {e}")
        except Exception as e:
            print(f"处理过程中发生错误: {e}")
        
        return None
    
    def validate_command(self, command: Dict[str, Any]) -> bool:
        """
        验证命令格式是否符合要求
        
        Args:
            command: 从LLM获取的命令字典
            
        Returns:
            如果命令格式有效则返回True，否则返回False
        """
        # 检查必要字段是否存在
        required_fields = ["target", "task", "color", "destination"]
        for field in required_fields:
            if field not in command:
                print(f"命令缺少必要字段: {field}")
                return False
        
        # 检查抓取方式是否有效
        if "task" in command:
            valid_methods = ["up", "down", "move", "select"]
            if command["task"] not in valid_methods:
                print(f"无效的抓取方式: {command['task']}")
                return False
        
        return True
    
    def listen_and_process(self) -> Optional[Dict[str, Any]]:
        """
        完整的语音识别和处理流程
        
        Returns:
            处理后的命令字典，如果处理失败则返回None
        """
        # 1. 获取语音输入并转换为文本
        text = self.listen_microphone()
        if not text:
            return None
        
        # 2. 使用LLM处理文本
        command = self.process_with_llm(text)
        if not command:
            return None
        
        # 3. 验证命令格式
        if not self.validate_command(command):
            return None
        
        return command
    
    def format_command_output(self, command: Dict[str, Any]) -> str:
        """
        将命令格式化为易读的输出
        
        Args:
            command: 命令字典
            
        Returns:
            格式化后的命令字符串
        """
        output = "识别到的机器人指令:\n"
        output += f"- 抓取对象: {command.get('target', '未指定')}\n"
        output += f"- 对象颜色: {command.get('color', '未指定')}\n"
        output += f"- 抓取方式: {command.get('task', '未指定')}\n"
        
        if "目的地" in command:
            output += f"- 目的地: {command['destination']}\n"
        
        # 添加其他可能的参数
        for key, value in command.items():
            if key not in ["task", "target", "destination", "color"]:
                output += f"- {key}: {value}\n"
        
        return output
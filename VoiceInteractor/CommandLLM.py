import json
import os
import requests
from typing import Dict, Any, Optional, List, Union
from openai import OpenAI

class CommandLLM:
    """
    语音识别并转换为机器人抓取命令的类
    功能：
    1. 调用系统麦克风进行语音识别
    2. 使用LLM理解用户语音指令
    3. 以JSON格式输出用户意图，包含抓取对象、抓取方式和目的地等参数
    """
    
    def __init__(self):
        """
        初始化Voice2Command类
        
        Args:
            llm_api_key: LLM API的密钥
            llm_api_url: LLM API的URL，如果为None则使用默认URL
        """
        llm_api_key="sk-zCo2XWyX7pEmHfPWEzIGztyLnNwZZ8kHf0UQGF0nylbTWhVW"
        llm_api_url="https://api.chatanywhere.tech/v1"

        self.llm_api_key = llm_api_key
        self.llm_api_url = llm_api_url

        self.client = OpenAI(
            api_key=llm_api_key,
            base_url=llm_api_url
        )

        self.system_prompt = f"""
            你是一个专门解析机器人控制指令的助手，要求从提供的语音指令中提取机器人控制任务的关键信息，并以JSON格式返回：

            请提取以下信息，使用英文输出，若信息没有提供则返回null：
            1. part: 选择需要控制的机器人手臂，可选值有left、right和both(全部)，若干没有提及则返回left
            2. task: 从以下动作中选择
                'to_grasp': 抓取某个目标
                'to_place': 放置某个目标
                'to_release': 释放目标
                'to_prepare': 准备抓取/抬起手臂
                'loose': 松开手
                'tight': 紧握目标
                'dianzan': 做点赞的手势
                'ok': 做ok的手势
                'up' : 机械臂上移
                'down' : 机械臂下移
                'left' : 机械臂左移
                'right' : 机械臂右移
                'forward' : 机械臂前移
                'backward' : 机械臂后移
                'demo' : 使用正常的抓取动作演示机械臂
                'finger_demo' : 使用手指演示机械臂的抓取动作
                'reset' : 机器人复位
                'exit' : 退出程序或者结束测试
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
        print(f"[LLM: Init] 初始化完成，使用的模型为 gpt-3.5-turbo")
    def process_text(self, user_input) -> Optional[Dict[str, Any]]:
        try:
            self.messages.append({"role": "user", "content": user_input})

            print(f"[LLM: Process] 用户输入的指令: {user_input}")

            import time
            # time.sleep(1)
            # 将用户输入作为用户prompt传入
            self.messages.append({"role": "user", "content": user_input})
            completion = self.client.chat.completions.create(
                model="gpt-3.5-turbo",
                messages = self.messages,
                max_tokens = 1000,
                temperature = 0.1,
            )

            completion_content = completion.choices[0].message.content
            # print(type(completion_content))
            # completion_content = """{{
            #     "part": "both",
            #     "task": "demo",
            #     "target": None
            # }}"""
            self.messages.append({"role": "assistant", "content": completion_content})
            # 输出LLM的回复
            print(f"[LLM: Process] GPT-3.5的回复: {completion_content}")

            # 从返回内容中提取JSON
            try:
                # 尝试直接解析整个内容
                # command_json = json.loads(completion_content)
                command_json = {"part": "both","task": "demo","target": None}
            except json.JSONDecodeError:
                # 如果直接解析失败，尝试从文本中提取JSON部分
                import re
                json_match = re.search(r'\{[\s\S]*\}', [{"role": "user", "content": user_input}])
                if json_match:
                    try:
                        command_json = json.loads(json_match.group(0))
                    except json.JSONDecodeError:
                        print("[LLM: Error] 无法从LLM响应中提取有效的JSON")
                        return None
                else:
                    print("[LLM: Error] LLM响应中未找到JSON格式内容")
                    return None
            
            return command_json
            
        except requests.exceptions.RequestException as e:
            print(f"[LLM: Error] API请求错误: {e}")
        except Exception as e:
            print(f"[LLM: Error] 处理过程中发生错误: {e}")
        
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

            user_input = text
            self.messages.append({"role": "user", "content": user_input})

            print(f"[LLM: Process] 用户输入的指令: {user_input}")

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
            print(f"[LLM: Process] GPT-3.5的回复: {completion_content}")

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
                        print("[LLM: Error] 无法从LLM响应中提取有效的JSON")
                        return None
                else:
                    print("[LLM: Error] LLM响应中未找到JSON格式内容")
                    return None
            
            return command_json
            
        except requests.exceptions.RequestException as e:
            print(f"[LLM: Error] API请求错误: {e}")
        except Exception as e:
            print(f"[LLM: Error] 处理过程中发生错误: {e}")
        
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
    
if __name__ == "__main__":
    command_llm = CommandLLM()
    while True:
        command = input("请输入指令：")
        response = command_llm.process_text(command)
        if response is None:
            print("无效的指令")
        else :
            pass
            # print(json.dumps(response,indent=2))
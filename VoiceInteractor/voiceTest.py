import json
from voice2Command import Voice2Command

# https://cloud.tencent.com/developer/article/2414859

voice_cmd = None
def test_voice_recognition():
    """
    测试语音识别功能
    """

    global voice_cmd
    
    # 测试语音识别和处理
    print("开始测试语音识别和命令处理...")
    command = voice_cmd.listen_and_process()
    
    if command:
        print("\n命令处理成功!")
        print(voice_cmd.format_command_output(command))
        print("\nJSON格式输出:")
        print(json.dumps(command, ensure_ascii=False, indent=2))
    else:
        print("\n命令处理失败")

def test_with_mock_input(mock_text):
    """
    使用模拟输入测试LLM处理功能
    
    Args:
        mock_text: 模拟的语音输入文本
    """
    global voice_cmd
    
    # 使用模拟文本测试LLM处理
    print(f"\n使用模拟输入: \"{mock_text}\"")
    command = voice_cmd.process_with_llm(mock_text)
    
    if command and voice_cmd.validate_command(command):
        print("\n命令处理成功!")
        print(voice_cmd.format_command_output(command))
        print("\nJSON格式输出:")
        print(json.dumps(command, ensure_ascii=False, indent=2))
    else:
        print("\n命令处理失败")

def main():

    api_key = "sk-zCo2XWyX7pEmHfPWEzIGztyLnNwZZ8kHf0UQGF0nylbTWhVW"
    if not api_key:
        print("警告: 未设置OPENAI_API_KEY环境变量，请设置后再运行")
        api_key = input("请输入OpenAI API密钥: ")
    
    # 创建Voice2Command实例
    global voice_cmd
    voice_cmd = Voice2Command(llm_api_key="sk-zCo2XWyX7pEmHfPWEzIGztyLnNwZZ8kHf0UQGF0nylbTWhVW",
                              llm_api_url="https://api.chatanywhere.tech/v1")
    
    while(True):
        print("===== 机器人语音指令测试程序 =====")
        print("1. 请输入文本进行对话")
        print("2. 输入quit退出")
        text = input("请输入文本：")
        if text == "quit":
            break
        elif text:
            print("用户输入：", text)
            command = voice_cmd.process_with_llm(text)
            if command and voice_cmd.validate_command(command):
                print("\n命令处理成功!")
                print(voice_cmd.format_command_output(command))
                print("\nJSON格式输出:")
                print(json.dumps(command, ensure_ascii=False, indent=2))
            else:
                print("\n命令处理失败")

    while(True):
        print("===== 机器人语音指令测试程序 =====")
        print("1. 使用麦克风进行语音识别测试")
        print("2. 使用模拟文本进行测试")
        print("3. 退出")
        
        choice = input("请选择测试方式 (1/2/3): ")
        
        if choice == "1":
            test_voice_recognition()
        elif choice == "2":
            examples = [
                "请机器人拿起桌子上的红色苹果",
                "把蓝色方块放到箱子里",
                "将桌子上的书移动到书架上",
                "帮我分拣这些水果，把苹果放左边，香蕉放右边"
            ]
            
            print("\n示例输入:")
            for i, example in enumerate(examples, 1):
                print(f"{i}. {example}")
            
            choice = input("\n请选择示例 (1-4) 或输入自定义文本: ")
            try:
                idx = int(choice) - 1
                if 0 <= idx < len(examples):
                    mock_text = examples[idx]
                else:
                    mock_text = choice
            except ValueError:
                mock_text = choice
            
            test_with_mock_input(mock_text)
        elif choice == "3":
            print("退出测试程序")
            return
        else:
            print("无效选择")

if __name__ == "__main__":
    main()
import socket
import sys

def simple_client():
    server_address = '192.168.33.80'  # 服务器地址
    port = 8080  # 服务器端口号
    
    try:
        # 创建套接字并连接到服务器
        client_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        client_socket.connect((server_address, port))
        
        print(f"已连接到服务器: {server_address} 在端口 {port}")
        
        # 从标准输入读取用户输入，并发送到服务器
        while True:
            # 获取用户输入
            user_input = input()

            # 如果用户输入"exit"，则断开连接
            if user_input.lower() == "exit":
                break
            
            # 发送数据到服务器
            client_socket.sendall(user_input.encode('utf-8') + b'\n')
            
            # {"command":"movej_p","pose":[100000,-400000,-200000,1000,-1000,0],"v":20,"r":0} # 关节位姿
            # {"command":"movel_p","pose":[-20561,-338849,-334582,-2162,-161,2408],"v":50,"r":0} # 笛卡尔位姿}
            # {"command":"movej","joint":[10100,200,20300,30400,500,20600],"v":50,"r":0} # 关节角度
            # {"command":"movej","joint":[0, -90000, 0 , 0, 0, 0],"v":20,"r":0}

            try:
                # 设置接收超时时间（秒）
                client_socket.settimeout(10)
                # 从服务器读取响应
                response = client_socket.recv(1024).decode('utf-8').strip()
                print(f"服务器响应: {response}")
            except socket.timeout:
                print("错误: 服务器响应超时")
            finally:
                # 重置超时设置，使用户输入不受影响
                client_socket.settimeout(None)
                
    except socket.error as e:
        print(f"套接字错误: {e}")
    except Exception as e:
        print(f"错误: {e}")
    finally:
        # 关闭连接
        client_socket.close()

if __name__ == "__main__":
    simple_client()

import socket

def main():
    port = 12345  # 服务器监听的端口号
    
    try:
        # 创建服务器套接字
        server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        server_socket.bind(('192.168.4.99', 12345))
        server_socket.listen(1)
        
        print("服务器已启动，等待客户端连接...")
        
        # 接受客户端连接
        client_socket, _ = server_socket.accept()
        print("客户端已连接")
        
        try:
            # 创建文件类接口用于读写
            client_in = client_socket.makefile('r')
            client_out = client_socket.makefile('w')
            
            # 从客户端读取消息
            for input_line in client_in:
                input_line = input_line.strip()
                print("收到客户端消息: " + input_line)
                
                # 向客户端发送响应
                client_out.write(input_line + "\n")
                client_out.flush()
                
        except Exception as e:
            print("客户端连接出错: " + str(e))
        finally:
            client_socket.close()
            
    except Exception as e:
        print("服务器启动出错: " + str(e))
    finally:
        server_socket.close()

if __name__ == "__main__":
    main()

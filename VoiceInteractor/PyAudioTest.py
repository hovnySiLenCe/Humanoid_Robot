import pyaudio
import wave
import time

# 录音参数
FORMAT = pyaudio.paInt16  # 16位采样格式
CHANNELS = 1              # 单声道
RATE = 44100              # 采样率 (Hz)
RECORD_SECONDS = 5        # 录制时长
OUTPUT_FILENAME = "output.wav"  # 输出文件名

# 初始化PyAudio
audio = pyaudio.PyAudio()

# 打印可用设备
print("可用音频输入设备：")
for i in range(audio.get_device_count()):
    dev = audio.get_device_info_by_index(i)
    if dev['maxInputChannels'] > 0:
        print(f"{i}: {dev['name']} (输入通道: {dev['maxInputChannels']})")

# 打开音频流
stream = audio.open(format=FORMAT,
                    channels=CHANNELS,
                    rate=RATE,
                    input=True,
                    frames_per_buffer=1024)

print(f"开始录音，时长{RECORD_SECONDS}秒...")
frames = []

# 录制音频
for _ in range(0, int(RATE / 1024 * RECORD_SECONDS)):
    data = stream.read(1024, exception_on_overflow=False)
    frames.append(data)

print("录音结束")

# 停止并关闭流
stream.stop_stream()
stream.close()
audio.terminate()

# 保存为WAV文件
with wave.open(OUTPUT_FILENAME, 'wb') as wf:
    wf.setnchannels(CHANNELS)
    wf.setsampwidth(audio.get_sample_size(FORMAT))
    wf.setframerate(RATE)
    wf.writeframes(b''.join(frames))

print(f"音频已保存为 {OUTPUT_FILENAME}")
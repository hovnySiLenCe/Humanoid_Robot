import sounddevice as sd
import numpy as np

duration = 3  # 秒
fs = 44100  # 采样率

print("Recording...")
recording = sd.rec(int(duration * fs), samplerate=fs, channels=1)
sd.wait()  # 等待录制完成
print("Playback...")
sd.play(recording, fs)
sd.wait()  # 等待播放完成
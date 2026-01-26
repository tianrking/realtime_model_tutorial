#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
阿里云 Qwen-Omni-Realtime Manual 模式示例

功能：手动控制语音发送（按下空格键开始说话，松开发送）
模型：qwen3-omni-flash-realtime
"""

import os
import base64
import time
import threading
import pyaudio
import pynput.keyboard
from dashscope.audio.qwen_omni import (
    MultiModality,
    OmniRealtimeCallback,
    OmniRealtimeConversation
)
import dashscope


# ==================== 配置参数 ====================
REGION = 'cn'
BASE_DOMAIN = 'dashscope.aliyuncs.com' if REGION == 'cn' else 'dashscope-intl.aliyuncs.com'
API_URL = f'wss://{BASE_DOMAIN}/api-ws/v1/realtime'
dashscope.api_key = os.getenv('DASHSCOPE_API_KEY')

MODEL = 'qwen3-omni-flash-realtime'
VOICE = 'Cherry'
INSTRUCTIONS = "你是个人助理小云，请用幽默风趣的方式回答用户问题"


# ==================== 回调处理类 ====================
class ManualCallback(OmniRealtimeCallback):
    def __init__(self, pya):
        self.pya = pya
        self.out = None

    def on_open(self):
        print("✓ 连接已建立")
        self.out = self.pya.open(
            format=pyaudio.paInt16,
            channels=1,
            rate=24000,
            output=True
        )

    def on_event(self, response):
        event_type = response.get('type')

        if event_type == 'response.audio.delta':
            self.out.write(base64.b64decode(response['delta']))

        elif event_type == 'response.audio_transcript.done':
            print(f"\n[AI] {response['transcript']}\n")


# ==================== Manual 模式主程序 ====================
class ManualModeConversation:
    """手动控制发送的对话类"""

    def __init__(self):
        self.pya = pyaudio.PyAudio()
        self.callback = ManualCallback(self.pya)
        self.conv = OmniRealtimeConversation(
            model=MODEL,
            callback=self.callback,
            url=API_URL
        )
        self.is_recording = False
        self.audio_buffer = []

        # 连接并配置会话（关闭 VAD，使用手动模式）
        self.conv.connect()
        self.conv.update_session(
            output_modalities=[MultiModality.AUDIO, MultiModality.TEXT],
            voice=VOICE,
            instructions=INSTRUCTIONS,
            turn_detection=None  # Manual 模式：关闭 VAD
        )

    def record_audio(self):
        """录音线程"""
        mic = self.pya.open(
            format=pyaudio.paInt16,
            channels=1,
            rate=16000,
            input=True,
            frames_per_buffer=3200
        )

        print("\n🎤 按住空格键说话，松开发送...")

        while True:
            if self.is_recording:
                audio_data = mic.read(3200, exception_on_overflow=False)
                self.audio_buffer.append(audio_data)
                # 实时发送到缓冲区
                self.conv.append_audio(
                    base64.b64encode(audio_data).decode()
                )
            time.sleep(0.01)

    def on_press(self, key):
        """按键按下：开始录音"""
        if key == pynput.keyboard.Key.space and not self.is_recording:
            self.is_recording = True
            self.audio_buffer = []
            print("\n🔴 录音中... (松开空格发送)")

    def on_release(self, key):
        """按键松开：停止录音并发送"""
        if key == pynput.keyboard.Key.space and self.is_recording:
            self.is_recording = False
            print("⏹ 发送中...")
            # 提交音频缓冲区
            self.conv.commit_audio()

    def run(self):
        """启动对话"""
        # 启动录音线程
        record_thread = threading.Thread(target=self.record_audio, daemon=True)
        record_thread.start()

        # 启动键盘监听
        print("="*50)
        print("Manual 模式已启动")
        print("操作说明：")
        print("  - 按住空格键：开始录音")
        print("  - 松开空格键：发送并获取 AI 回复")
        print("  - 按 ESC 键：退出程序")
        print("="*50 + "\n")

        with pynput.keyboard.Listener(
            on_press=self.on_press,
            on_release=self.on_release
        ) as listener:
            listener.join()


if __name__ == '__main__':
    try:
        app = ManualModeConversation()
        app.run()
    except KeyboardInterrupt:
        print("\n✓ 程序已退出")

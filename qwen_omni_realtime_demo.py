#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
阿里云 Qwen-Omni-Realtime 实时多模态模型示例

功能：实现与 AI 的实时语音对话
模型：qwen3-omni-flash-realtime
"""

import os
import base64
import time
import pyaudio
from dashscope.audio.qwen_omni import (
    MultiModality,
    AudioFormat,
    OmniRealtimeCallback,
    OmniRealtimeConversation
)
import dashscope


# ==================== 配置参数 ====================
# 地域配置：'cn' 表示中国内地（北京），'intl' 表示国际（新加坡）
REGION = 'cn'

# API 地址
BASE_DOMAIN = 'dashscope.aliyuncs.com' if REGION == 'cn' else 'dashscope-intl.aliyuncs.com'
API_URL = f'wss://{BASE_DOMAIN}/api-ws/v1/realtime'

# 配置 API Key（建议设置环境变量 DASHSCOPE_API_KEY）
# 如未设置环境变量，请用你的 API Key 替换下面一行
dashscope.api_key = os.getenv('DASHSCOPE_API_KEY')

# 模型配置
MODEL = 'qwen3-omni-flash-realtime'
VOICE = 'Cherry'  # 音色：Cherry, Serena, Ethan, Chelsie, Momo 等
INSTRUCTIONS = "你是个人助理小云，请用幽默风趣的方式回答用户的问题"


# ==================== 回调处理类 ====================
class SimpleCallback(OmniRealtimeCallback):
    """处理来自模型的实时响应"""

    def __init__(self, pya):
        self.pya = pya
        self.out = None

    def on_open(self):
        """连接建立时初始化音频输出流"""
        print("✓ WebSocket 连接已建立")
        self.out = self.pya.open(
            format=pyaudio.paInt16,
            channels=1,
            rate=24000,
            output=True
        )

    def on_event(self, response):
        """处理接收到的各类事件"""
        event_type = response.get('type')

        # 播放音频
        if event_type == 'response.audio.delta':
            audio_data = base64.b64decode(response['delta'])
            self.out.write(audio_data)

        # 显示用户说话的转录文本
        elif event_type == 'conversation.item.input_audio_transcription.completed':
            print(f"\n[用户] {response['transcript']}")

        # 显示 AI 回复的文本
        elif event_type == 'response.audio_transcript.done':
            print(f"[AI] {response['transcript']}")

        # 检测到语音开始
        elif event_type == 'input_audio_buffer.speech_started':
            print("\n🎤 检测到语音开始...")

        # 检测到语音结束
        elif event_type == 'input_audio_buffer.speech_stopped':
            print("⏹ 检测到语音结束")


# ==================== 主程序 ====================
def main():
    """主函数：初始化并运行实时对话"""

    # 1. 初始化 PyAudio
    print("正在初始化音频设备...")
    pya = pyaudio.PyAudio()

    # 2. 创建回调和会话
    callback = SimpleCallback(pya)
    conv = OmniRealtimeConversation(
        model=MODEL,
        callback=callback,
        url=API_URL
    )

    # 3. 建立连接并配置会话
    print("正在连接服务器...")
    conv.connect()

    conv.update_session(
        output_modalities=[MultiModality.AUDIO, MultiModality.TEXT],
        voice=VOICE,
        instructions=INSTRUCTIONS,
        # VAD 配置（语音活动检测）
        turn_detection={
            'type': 'server_vad',
            'threshold': 0.5,              # 检测阈值（0-1）
            'silence_duration_ms': 800     # 静音持续时间（毫秒）
        }
    )

    # 4. 初始化音频输入流（麦克风）
    print("\n" + "="*50)
    print("对话已开始！")
    print("对着麦克风说话，AI 会自动检测并回复")
    print("按 Ctrl+C 退出")
    print("="*50 + "\n")

    mic = pya.open(
        format=pyaudio.paInt16,
        channels=1,
        rate=16000,
        input=True
    )

    # 5. 主循环：持续读取音频并发送
    try:
        while True:
            # 读取音频数据（3200 字节 ≈ 100ms）
            audio_data = mic.read(3200, exception_on_overflow=False)

            # 将音频数据编码为 Base64 并发送
            conv.append_audio(
                base64.b64encode(audio_data).decode()
            )

            # 短暂休眠以避免过度占用 CPU
            time.sleep(0.01)

    except KeyboardInterrupt:
        print("\n\n正在关闭连接...")

    finally:
        # 清理资源
        conv.close()
        mic.close()
        callback.out.close()
        pya.terminate()
        print("✓ 对话已结束，再见！")


if __name__ == '__main__':
    main()

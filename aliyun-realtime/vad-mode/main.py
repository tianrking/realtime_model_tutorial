#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
阿里云 Qwen-Omni-Realtime - VAD 模式示例

VAD（Voice Activity Detection）语音活动检测模式
- 服务端自动检测语音起止
- 适用于语音通话、智能客服等场景
"""

import os
import sys
import base64
import time
from pathlib import Path

# 添加项目根目录到路径
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

try:
    import pyaudio
    from dashscope.audio.qwen_omni import (
        MultiModality,
        OmniRealtimeCallback,
        OmniRealtimeConversation
    )
    import dashscope
except ImportError as e:
    print(f"❌ 缺少依赖包，请运行: uv sync --extra core --extra audio")
    print(f"错误详情: {e}")
    sys.exit(1)

# ==================== 配置参数 ====================
# 从环境变量加载配置
from dotenv import load_dotenv
load_dotenv()

REGION = os.getenv('REGION', 'cn')
BASE_DOMAIN = 'dashscope.aliyuncs.com' if REGION == 'cn' else 'dashscope-intl.aliyuncs.com'
API_URL = f'wss://{BASE_DOMAIN}/api-ws/v1/realtime'

# API Key 配置
dashscope.api_key = os.getenv('DASHSCOPE_API_KEY')
if not dashscope.api_key or dashscope.api_key.startswith('sk-xxx'):
    print("❌ 请先在 .env 文件中配置有效的 DASHSCOPE_API_KEY")
    sys.exit(1)

# 模型配置
MODEL = os.getenv('MODEL', 'qwen3-omni-flash-realtime')
VOICE = os.getenv('VOICE', 'Cherry')
INSTRUCTIONS = "你是个人助理小云，请用幽默风趣的方式回答用户的问题"


# ==================== 回调处理类 ====================
class VADCallback(OmniRealtimeCallback):
    """
    VAD 模式回调处理器
    处理来自模型的各类实时事件
    """

    def __init__(self, pya):
        self.pya = pya
        self.out = None
        self.speech_started = False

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

        # ============ 音频输出 ============
        if event_type == 'response.audio.delta':
            # 播放流式音频
            audio_data = base64.b64decode(response['delta'])
            self.out.write(audio_data)

        # ============ 文本输出 ============
        elif event_type == 'conversation.item.input_audio_transcription.completed':
            # 显示用户说话的转录文本
            transcript = response.get('transcript', '').strip()
            if transcript:
                print(f"\n👤 用户: {transcript}")

        elif event_type == 'response.audio_transcript.done':
            # 显示 AI 回复的完整文本
            transcript = response.get('transcript', '').strip()
            if transcript:
                print(f"🤖 AI: {transcript}")

        # ============ VAD 事件 ============
        elif event_type == 'input_audio_buffer.speech_started':
            # 检测到语音开始
            if not self.speech_started:
                print("\n🎤 [检测到语音开始...]", end='', flush=True)
                self.speech_started = True

        elif event_type == 'input_audio_buffer.speech_stopped':
            # 检测到语音结束
            print(" [语音结束]", end='', flush=True)
            self.speech_started = False

        # ============ 会话事件 ============
        elif event_type == 'session.created':
            print("✓ 会话已创建")

        elif event_type == 'session.updated':
            print("✓ 会话配置已更新")

        elif event_type == 'response.done':
            # 响应完成
            print()


# ==================== 主程序 ====================
def main():
    """VAD 模式主函数"""

    print("=" * 60)
    print("🎙️ Qwen-Omni-Realtime - VAD 模式")
    print("=" * 60)
    print(f"📍 模型: {MODEL}")
    print(f"🎭 音色: {VOICE}")
    print(f"🌐 地域: {REGION.upper()}")
    print("=" * 60)

    # 1. 初始化 PyAudio
    print("\n正在初始化音频设备...")
    try:
        pya = pyaudio.PyAudio()
    except Exception as e:
        print(f"❌ 音频设备初始化失败: {e}")
        print("💡 提示: 请确保已安装 portaudio 系统库")
        sys.exit(1)

    # 2. 创建回调和会话
    callback = VADCallback(pya)
    conv = OmniRealtimeConversation(
        model=MODEL,
        callback=callback,
        url=API_URL
    )

    # 3. 建立连接并配置会话
    print("正在连接服务器...")
    try:
        conv.connect()
    except Exception as e:
        print(f"❌ 连接失败: {e}")
        sys.exit(1)

    # 配置 VAD 会话
    conv.update_session(
        output_modalities=[MultiModality.AUDIO, MultiModality.TEXT],
        voice=VOICE,
        instructions=INSTRUCTIONS,
        # VAD 配置（语音活动检测）
        turn_detection={
            'type': 'server_vad',
            'threshold': 0.5,              # 检测阈值 (0-1)
            'silence_duration_ms': 800     # 静音持续时间（毫秒）
        }
    )

    # 4. 初始化音频输入流（麦克风）
    try:
        mic = pya.open(
            format=pyaudio.paInt16,
            channels=1,
            rate=16000,
            input=True
        )
    except Exception as e:
        print(f"❌ 麦克风打开失败: {e}")
        print("💡 提示: 请确保已授予麦克风权限")
        sys.exit(1)

    # 5. 主循环：持续读取音频并发送
    print("\n" + "=" * 60)
    print("🎯 对话已开始！")
    print("=" * 60)
    print("💡 使用说明:")
    print("  • 直接对着麦克风说话")
    print("  • AI 会自动检测语音起止并回复")
    print("  • 按 Ctrl+C 退出程序")
    print("=" * 60 + "\n")

    try:
        while True:
            # 读取音频数据（3200 字节 ≈ 100ms @ 16kHz）
            audio_data = mic.read(3200, exception_on_overflow=False)

            # 将音频数据编码为 Base64 并发送
            conv.append_audio(
                base64.b64encode(audio_data).decode()
            )

            # 短暂休眠以避免过度占用 CPU
            time.sleep(0.01)

    except KeyboardInterrupt:
        print("\n\n👋 正在关闭连接...")

    finally:
        # 清理资源
        conv.close()
        mic.close()
        callback.out.close()
        pya.terminate()
        print("✓ 对话已结束，再见！")


if __name__ == '__main__':
    main()

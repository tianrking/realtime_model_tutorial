#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
阿里云 Qwen-Omni-Realtime - Manual 模式示例

Manual 模式（手动控制）
- 用户通过按键控制语音发送
- 适用于需要精确控制对话时机的场景
- 操作方式：按住空格键说话，松开发送
"""

import os
import sys
import base64
import time
import threading
from pathlib import Path

# 添加项目根目录到路径
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

try:
    import pyaudio
    import pynput.keyboard
    from dashscope.audio.qwen_omni import (
        MultiModality,
        OmniRealtimeCallback,
        OmniRealtimeConversation
    )
    import dashscope
except ImportError as e:
    print(f"❌ 缺少依赖包，请运行: uv sync --extra all")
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
INSTRUCTIONS = "你是个人助理小云，请用幽默风趣的方式回答用户问题"


# ==================== 回调处理类 ====================
class ManualCallback(OmniRealtimeCallback):
    """
    Manual 模式回调处理器
    """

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
            transcript = response.get('transcript', '').strip()
            if transcript:
                print(f"\n👤 用户: {transcript}")

        # 显示 AI 回复的文本
        elif event_type == 'response.audio_transcript.done':
            transcript = response.get('transcript', '').strip()
            if transcript:
                print(f"🤖 AI: {transcript}")

        elif event_type == 'session.created':
            print("✓ 会话已创建")

        elif event_type == 'session.updated':
            print("✓ 会话配置已更新")


# ==================== Manual 模式主程序 ====================
class ManualModeConversation:
    """
    Manual 模式对话管理类
    通过键盘控制录音和发送
    """

    def __init__(self):
        # 初始化 PyAudio
        try:
            self.pya = pyaudio.PyAudio()
        except Exception as e:
            print(f"❌ 音频设备初始化失败: {e}")
            sys.exit(1)

        # 创建回调和会话
        self.callback = ManualCallback(self.pya)
        self.conv = OmniRealtimeConversation(
            model=MODEL,
            callback=self.callback,
            url=API_URL
        )

        # 录音状态
        self.is_recording = False
        self.audio_buffer = []
        self.should_exit = False

        # 连接并配置会话（关闭 VAD，使用手动模式）
        print("正在连接服务器...")
        try:
            self.conv.connect()
            self.conv.update_session(
                output_modalities=[MultiModality.AUDIO, MultiModality.TEXT],
                voice=VOICE,
                instructions=INSTRUCTIONS,
                turn_detection=None  # Manual 模式：关闭 VAD
            )
        except Exception as e:
            print(f"❌ 连接失败: {e}")
            sys.exit(1)

    def record_audio(self):
        """录音线程：持续读取麦克风数据"""
        try:
            mic = self.pya.open(
                format=pyaudio.paInt16,
                channels=1,
                rate=16000,
                input=True,
                frames_per_buffer=3200
            )
        except Exception as e:
            print(f"❌ 麦克风打开失败: {e}")
            sys.exit(1)

        while not self.should_exit:
            if self.is_recording:
                audio_data = mic.read(3200, exception_on_overflow=False)
                self.audio_buffer.append(audio_data)
                # 实时发送到缓冲区
                self.conv.append_audio(
                    base64.b64encode(audio_data).decode()
                )
            time.sleep(0.01)

        mic.close()

    def on_press(self, key):
        """按键按下事件处理"""
        try:
            # 按空格键：开始录音
            if key == pynput.keyboard.Key.space and not self.is_recording:
                self.is_recording = True
                self.audio_buffer = []
                print("\n🔴 录音中... (松开空格发送)")

            # 按 ESC 键：退出程序
            elif key == pynput.keyboard.Key.esc:
                self.should_exit = True
                return False  # 停止监听器
        except Exception as e:
            print(f"错误: {e}")

    def on_release(self, key):
        """按键松开事件处理"""
        try:
            # 松开空格键：停止录音并发送
            if key == pynput.keyboard.Key.space and self.is_recording:
                self.is_recording = False
                print("⏹ 发送中...")
                # 提交音频缓冲区，触发 AI 响应
                self.conv.commit_audio()
        except Exception as e:
            print(f"错误: {e}")

    def run(self):
        """启动 Manual 模式对话"""
        # 启动录音线程
        record_thread = threading.Thread(target=self.record_audio, daemon=True)
        record_thread.start()

        # 显示操作说明
        print("\n" + "=" * 60)
        print("🎙️ Qwen-Omni-Realtime - Manual 模式")
        print("=" * 60)
        print(f"📍 模型: {MODEL}")
        print(f"🎭 音色: {VOICE}")
        print(f"🌐 地域: {REGION.upper()}")
        print("=" * 60)
        print("🎯 操作说明:")
        print("  ┌─────────────────────────────────────┐")
        print("  │  按住空格键 ───>  开始录音          │")
        print("  │  松开空格键 ───>  发送并获取 AI 回复 │")
        print("  │  按 ESC 键    ───>  退出程序        │")
        print("  └─────────────────────────────────────┘")
        print("=" * 60 + "\n")

        # 启动键盘监听
        with pynput.keyboard.Listener(
            on_press=self.on_press,
            on_release=self.on_release
        ) as listener:
            listener.join()

        # 清理资源
        print("\n👋 正在关闭连接...")
        self.conv.close()
        self.callback.out.close()
        self.pya.terminate()
        print("✓ 程序已退出，再见！")


# ==================== 主程序入口 ====================
def main():
    """主函数入口"""
    try:
        app = ManualModeConversation()
        app.run()
    except KeyboardInterrupt:
        print("\n✓ 程序已退出")
    except Exception as e:
        print(f"❌ 发生错误: {e}")
        sys.exit(1)


if __name__ == '__main__':
    main()

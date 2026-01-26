#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
阿里云 Qwen-Omni-Realtime - WebSocket 原生模式示例

使用原生 WebSocket 协议直接接入，不依赖 DashScope SDK
- 适合需要深度定制的场景
- 完全控制事件处理流程
"""

import os
import sys
import json
import base64
import time
import threading
from pathlib import Path

# 添加项目根目录到路径
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

try:
    import websocket
    import pyaudio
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
API_URL = f'wss://{BASE_DOMAIN}/api-ws/v1/realtime?model=qwen3-omni-flash-realtime'

# API Key 配置
API_KEY = os.getenv('DASHSCOPE_API_KEY')
if not API_KEY or API_KEY.startswith('sk-xxx'):
    print("❌ 请先在 .env 文件中配置有效的 DASHSCOPE_API_KEY")
    sys.exit(1)

# 模型配置
VOICE = os.getenv('VOICE', 'Cherry')
INSTRUCTIONS = "你是个人助理小云，请用幽默风趣的方式回答用户的问题"

# 音频配置
INPUT_SAMPLE_RATE = 16000
OUTPUT_SAMPLE_RATE = 24000
CHANNELS = 1


# ==================== 工具函数 ====================
def generate_event_id():
    """生成事件 ID"""
    import uuid
    return str(uuid.uuid4())


def create_session_update_event():
    """创建 session.update 事件"""
    return {
        "event_id": generate_event_id(),
        "type": "session.update",
        "session": {
            "modalities": ["text", "audio"],
            "voice": VOICE,
            "input_audio_format": "pcm16",
            "output_audio_format": "pcm24",
            "instructions": INSTRUCTIONS,
            "turn_detection": {
                "type": "server_vad",
                "threshold": 0.5,
                "silence_duration_ms": 800
            }
        }
    }


# ==================== WebSocket 客户端 ====================
class QwenOmniWebSocketClient:
    """
    Qwen-Omni-Realtime WebSocket 原生客户端
    """

    def __init__(self, url, api_key):
        self.url = url
        self.api_key = api_key
        self.ws = None
        self.is_connected = False
        self.audio_output = None
        self.pya = None
        self.mic = None
        self.should_run = True

        # 状态跟踪
        self.speech_started = False

    def on_open(self, ws):
        """WebSocket 连接建立"""
        print("✓ WebSocket 连接已建立")
        self.is_connected = True

        # 初始化 PyAudio
        try:
            self.pya = pyaudio.PyAudio()

            # 初始化音频输出流
            self.audio_output = self.pya.open(
                format=pyaudio.paInt16,
                channels=CHANNELS,
                rate=OUTPUT_SAMPLE_RATE,
                output=True
            )

            # 初始化麦克风输入流
            self.mic = self.pya.open(
                format=pyaudio.paInt16,
                channels=CHANNELS,
                rate=INPUT_SAMPLE_RATE,
                input=True
            )
        except Exception as e:
            print(f"❌ 音频设备初始化失败: {e}")
            self.close()
            return

        # 发送会话配置
        session_event = create_session_update_event()
        ws.send(json.dumps(session_event))
        print("✓ 会话配置已发送")

        # 启动音频采集线程
        audio_thread = threading.Thread(target=self._audio_capture_loop, daemon=True)
        audio_thread.start()

    def on_message(self, ws, message):
        """处理接收到的消息"""
        try:
            data = json.loads(message)
            event_type = data.get('type')

            # 会话事件
            if event_type == 'session.created':
                print("✓ 会话已创建")

            elif event_type == 'session.updated':
                print("✓ 会话配置已更新")

            # VAD 事件
            elif event_type == 'input_audio_buffer.speech_started':
                if not self.speech_started:
                    print("\n🎤 [检测到语音...]", end='', flush=True)
                    self.speech_started = True

            elif event_type == 'input_audio_buffer.speech_stopped':
                print(" [结束]", end='', flush=True)
                self.speech_started = False

            # 文本转录
            elif event_type == 'conversation.item.input_audio_transcription.completed':
                transcript = data.get('transcript', '').strip()
                if transcript:
                    print(f"\n👤 用户: {transcript}")

            elif event_type == 'response.audio_transcript.done':
                transcript = data.get('transcript', '').strip()
                if transcript:
                    print(f"🤖 AI: {transcript}")

            # 音频输出
            elif event_type == 'response.audio.delta':
                audio_delta = data.get('delta')
                if audio_delta and self.audio_output:
                    try:
                        audio_data = base64.b64decode(audio_delta)
                        self.audio_output.write(audio_data)
                    except Exception as e:
                        print(f"音频解码错误: {e}")

        except json.JSONDecodeError as e:
            print(f"JSON 解析错误: {e}")
        except Exception as e:
            print(f"消息处理错误: {e}")

    def on_error(self, ws, error):
        """处理错误"""
        print(f"❌ WebSocket 错误: {error}")

    def on_close(self, ws, close_status_code, close_msg):
        """连接关闭"""
        print("✓ WebSocket 连接已关闭")
        self.is_connected = False
        self.should_run = False

    def _audio_capture_loop(self):
        """音频采集循环"""
        print("\n" + "=" * 60)
        print("🎯 对话已开始！")
        print("=" * 60)
        print("💡 使用说明:")
        print("  • 直接对着麦克风说话")
        print("  • AI 会自动检测语音起止并回复")
        print("  • 按 Ctrl+C 退出程序")
        print("=" * 60 + "\n")

        while self.should_run and self.is_connected:
            try:
                # 读取音频数据
                audio_data = self.mic.read(3200, exception_on_overflow=False)

                # 发送音频到服务器
                self.append_audio(audio_data)

                # 短暂休眠
                time.sleep(0.01)

            except Exception as e:
                if self.should_run:
                    print(f"音频采集错误: {e}")
                break

    def append_audio(self, audio_data):
        """发送音频数据到服务器"""
        if not self.is_connected:
            return

        event = {
            "event_id": generate_event_id(),
            "type": "input_audio_buffer.append",
            "audio": base64.b64encode(audio_data).decode()
        }
        self.ws.send(json.dumps(event))

    def commit_audio(self):
        """提交音频缓冲区（Manual 模式使用）"""
        if not self.is_connected:
            return

        event = {
            "event_id": generate_event_id(),
            "type": "input_audio_buffer.commit"
        }
        self.ws.send(json.dumps(event))

    def append_image(self, image_data):
        """发送图像数据到服务器"""
        if not self.is_connected:
            return

        event = {
            "event_id": generate_event_id(),
            "type": "input_image_buffer.append",
            "image": base64.b64encode(image_data).decode()
        }
        self.ws.send(json.dumps(event))

    def connect(self):
        """建立 WebSocket 连接"""
        headers = {
            "Authorization": f"Bearer {self.api_key}"
        }

        self.ws = websocket.WebSocketApp(
            self.url,
            header=headers,
            on_open=self.on_open,
            on_message=self.on_message,
            on_error=self.on_error,
            on_close=self.on_close
        )

        print("正在连接服务器...")
        self.ws.run_forever()

    def close(self):
        """关闭连接并清理资源"""
        self.should_run = False

        if self.ws:
            self.ws.close()

        if self.mic:
            self.mic.close()

        if self.audio_output:
            self.audio_output.close()

        if self.pya:
            self.pya.terminate()

        print("✓ 资源已清理")


# ==================== 主程序 ====================
def main():
    """主函数入口"""
    print("=" * 60)
    print("🔌 Qwen-Omni-Realtime - WebSocket 原生模式")
    print("=" * 60)
    print(f"📍 地址: {API_URL}")
    print(f"🎭 音色: {VOICE}")
    print(f"🌐 地域: {REGION.upper()}")
    print("=" * 60)

    client = QwenOmniWebSocketClient(API_URL, API_KEY)

    try:
        client.connect()
    except KeyboardInterrupt:
        print("\n👋 正在关闭连接...")
    finally:
        client.close()
        print("✓ 程序已退出，再见！")


if __name__ == '__main__':
    main()

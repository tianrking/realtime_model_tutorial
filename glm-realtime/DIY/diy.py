#!/usr/bin/env python3
"""
GLM-Realtime DIY 示例 - 从零实现实时语音对话

🎓 学习版示例：使用原生 WebSocket 协议从头实现与智谱 GLM-Realtime 的实时语音对话

依赖:
    pip install websocket-client pyaudio python-dotenv

运行:
    python diy.py
"""

import base64
import json
import os
import queue
import signal
import threading
import time
import wave
from io import BytesIO
from typing import Optional

import pyaudio
import websocket
from dotenv import load_dotenv

# ============================================================================
# 配置区
# ============================================================================

# 从环境变量获取 API Key
load_dotenv()
API_KEY = os.getenv("ZHIPU_API_KEY", "")
if not API_KEY:
    print("错误: 请设置 ZHIPU_API_KEY 环境变量")
    print("方式1: export ZHIPU_API_KEY=your_api_key")
    print("方式2: 在 .env 文件中设置 ZHIPU_API_KEY=your_api_key")
    exit(1)

# WebSocket 连接地址
WS_URL = "wss://open.bigmodel.cn/api/paas/v4/realtime"

# 音频配置
INPUT_SAMPLE_RATE = 16000  # 输入采样率
INPUT_CHANNELS = 1         # 单声道
INPUT_BITS = 16            # 16位
OUTPUT_SAMPLE_RATE = 24000 # 输出采样率 (GLM Realtime 固定 24kHz)
OUTPUT_CHANNELS = 1        # 单声道
OUTPUT_BITS = 16           # 16位

# 录音配置
CHUNK_SIZE = 3200          # 每次读取的采样点数 (100ms at 16kHz)
FRAME_DURATION = 0.1       # 每帧时长 (秒)

# VAD 配置
VAD_THRESHOLD = 0.5
VAD_SILENCE_DURATION = 800

# 会话配置
VOICE = "tongtong"  # 语音选择
TEMPERATURE = 0.8   # 温度参数

# ============================================================================
# 工具函数
# ============================================================================

def generate_event_id() -> str:
    """生成唯一事件 ID"""
    return f"evt_{int(time.time() * 1000)}"


def audio_to_wav_base64(audio_data: bytes, sample_rate: int, channels: int, bits: int) -> str:
    """
    将原始 PCM 音频数据转换为 WAV 格式的 Base64 编码

    Args:
        audio_data: 原始 PCM 音频数据
        sample_rate: 采样率
        channels: 声道数
        bits: 位深

    Returns:
        Base64 编码的 WAV 格式字符串
    """
    wav_io = BytesIO()
    with wave.open(wav_io, "wb") as wav_file:
        wav_file.setnchannels(channels)
        wav_file.setsampwidth(bits // 8)
        wav_file.setframerate(sample_rate)
        wav_file.writeframes(audio_data)
    wav_io.seek(0)
    return base64.b64encode(wav_io.getvalue()).decode("utf-8")


def base64_to_pcm(base64_data: str) -> bytes:
    """
    将 Base64 编码的音频数据解码为 PCM

    Args:
        base64_data: Base64 编码的字符串

    Returns:
        原始 PCM 音频数据
    """
    return base64.b64decode(base64_data)


# ============================================================================
# 客户端事件发送函数
# ============================================================================

def send_session_update(ws):
    """
    发送会话配置事件 (session.update)

    这是连接建立后的第一个事件，用于配置整个会话的参数
    """
    event = {
        "type": "session.update",
        "event_id": "",
        "session": {
            "input_audio_format": "wav",
            "output_audio_format": "pcm",
            "modalities": ["text", "audio"],
            "instructions": "你是一个友好、专业的 AI 助手。请用自然、流畅的方式与用户对话。",
            "voice": VOICE,
            "temperature": TEMPERATURE,
            "turn_detection": {
                "type": "server_vad",
                "threshold": VAD_THRESHOLD,
                "silence_duration_ms": VAD_SILENCE_DURATION
            },
            "beta_fields": {
                "chat_mode": "audio",
                "tts_source": "e2e",
                "auto_search": False
            },
            "tools": []
        }
    }
    ws.send(json.dumps(event))
    print("✓ 已发送 session.update 事件")


def send_audio_buffer_append(ws, audio_data: bytes):
    """
    发送音频数据 (input_audio_buffer.append)

    Args:
        ws: WebSocket 连接
        audio_data: 原始 PCM 音频数据
    """
    base64_audio = audio_to_wav_base64(
        audio_data, INPUT_SAMPLE_RATE, INPUT_CHANNELS, INPUT_BITS
    )
    event = {
        "type": "input_audio_buffer.append",
        "audio": base64_audio,
        "client_timestamp": int(time.time() * 1000)
    }
    ws.send(json.dumps(event))


# ============================================================================
# 音频播放器（带缓冲队列）
# ============================================================================

class AudioPlayer:
    """音频播放器 - 使用缓冲队列防止 ALSA underrun"""

    def __init__(self, sample_rate: int, channels: int, chunk_size: int = 4800):
        self.sample_rate = sample_rate
        self.channels = channels
        self.chunk_size = chunk_size
        self.audio = pyaudio.PyAudio()
        self.stream = None
        self.queue = queue.Queue(maxsize=50)  # 缓冲队列
        self.is_running = False
        self.play_thread = None

    def start(self):
        """启动播放器"""
        self.stream = self.audio.open(
            format=pyaudio.paInt16,
            channels=self.channels,
            rate=self.sample_rate,
            output=True,
            frames_per_buffer=self.chunk_size
        )
        self.is_running = True
        self.play_thread = threading.Thread(target=self._play_loop, daemon=True)
        self.play_thread.start()

    def _play_loop(self):
        """播放循环"""
        while self.is_running:
            try:
                # 从队列获取音频数据
                audio_data = self.queue.get(timeout=0.1)
                if audio_data and self.stream:
                    self.stream.write(audio_data)
            except queue.Empty:
                continue
            except Exception as e:
                if self.is_running:
                    break

    def add_audio(self, audio_data: bytes):
        """添加音频到队列"""
        try:
            self.queue.put_nowait(audio_data)
        except queue.Full:
            # 队列满时丢弃最旧的
            try:
                self.queue.get_nowait()
                self.queue.put_nowait(audio_data)
            except queue.Empty:
                pass

    def stop(self):
        """停止播放器"""
        self.is_running = False
        if self.play_thread:
            self.play_thread.join(timeout=1.0)
        if self.stream:
            self.stream.stop_stream()
            self.stream.close()
        self.audio.terminate()

    def is_active(self):
        """检查播放器是否活跃"""
        return self.is_running and self.stream and not self.stream.is_stopped()


# ============================================================================
# 服务端事件处理函数
# ============================================================================

class EventHandler:
    """统一的事件处理器"""

    def __init__(self, ws, audio_player: AudioPlayer):
        self.ws = ws
        self.audio_player = audio_player
        self.current_transcript = ""
        self.current_text = ""
        self.speech_started = False
        self.response_started = False

    def handle(self, data):
        """
        处理服务端事件

        Args:
            data: 服务端返回的 JSON 数据
        """
        event_type = data.get("type", "")

        # 会话事件
        if event_type == "session.created":
            print("✓ 会话已创建")

        elif event_type == "session.updated":
            print("✓ 会话配置已更新")

        elif event_type == "conversation.created":
            print("✓ 对话已创建")

        # 限流事件
        elif event_type == "rate_limits.updated":
            # 限流信息更新，静默处理
            pass

        # VAD 事件
        elif event_type == "input_audio_buffer.speech_started":
            self.speech_started = True
            print("\n🎤 [检测到语音...]", end="", flush=True)

        elif event_type == "input_audio_buffer.speech_stopped":
            if self.speech_started:
                print(" [语音结束]")
                self.speech_started = False

        elif event_type == "input_audio_buffer.committed":
            # 静默处理，避免日志过多
            pass

        # 会话项事件
        elif event_type == "conversation.item.created":
            # 静默处理
            pass

        elif event_type == "conversation.item.input_audio_transcription.completed":
            transcript = data.get("transcript", "")
            if transcript:
                print(f"\n👤 用户: {transcript}")

        # 响应生命周期事件
        elif event_type == "response.created":
            print("\n🤖 AI: ", end="", flush=True)
            self.current_transcript = ""
            self.current_text = ""
            self.response_started = True

        elif event_type == "response.output_item.added":
            # 输出项添加，静默处理
            pass

        elif event_type == "response.content_part.added":
            # 内容部分添加，静默处理
            pass

        # 文本输出事件（新增）
        elif event_type == "response.text.delta":
            delta = data.get("delta", "")
            if delta:
                self.current_text += delta
                print(delta, end="", flush=True)

        elif event_type == "response.text.done":
            # 文本输出完成
            pass

        # 音频转录事件
        elif event_type == "response.audio_transcript.delta":
            delta = data.get("delta", "")
            if delta:
                self.current_transcript += delta
                # 如果文本模式开启了，转录可能和文本重复，只显示一次
                if not self.current_text:
                    print(delta, end="", flush=True)

        elif event_type == "response.audio_transcript.done":
            # 转录完成
            pass

        # 音频输出事件
        elif event_type == "response.audio.delta":
            delta = data.get("delta", "")
            if delta and self.audio_player:
                try:
                    audio_bytes = base64_to_pcm(delta)
                    self.audio_player.add_audio(audio_bytes)
                except Exception as e:
                    pass  # 静默处理音频错误

        elif event_type == "response.audio.done":
            # 音频输出完成
            pass

        # 响应完成事件
        elif event_type == "response.done":
            status = data.get("response", {}).get("status", "")
            if status == "completed":
                print()  # 换行
            elif status == "cancelled":
                print("\n[响应已取消]")
            elif status == "incomplete":
                print("\n[响应未完成]")
            self.response_started = False

        # 函数调用事件
        elif event_type == "response.function_call_arguments.done":
            name = data.get("name", "")
            arguments = data.get("arguments", "")
            print(f"\n🔧 函数调用: {name}({arguments})")

        # 系统事件
        elif event_type == "heartbeat":
            # 心跳事件，静默处理
            pass

        elif event_type == "error":
            error = data.get("error", {})
            print(f"\n❌ 错误: {error.get('message', 'Unknown error')}")

        else:
            # 其他未知事件静默处理，避免干扰
            pass


# ============================================================================
# WebSocket 回调函数
# ============================================================================

class GLMRealtimeClient:
    """GLM-Realtime 客户端"""

    def __init__(self):
        self.ws: Optional[websocket.WebSocketApp] = None
        self.is_running = False
        self.audio_input: Optional[pyaudio.PyAudio] = None
        self.mic_stream = None
        self.audio_player: Optional[AudioPlayer] = None
        self.event_handler: Optional[EventHandler] = None

    def on_open(self, ws):
        """WebSocket 连接建立时的回调"""
        print("✓ 已连接到服务器")
        print("\n正在配置会话...")

        # 发送会话配置
        send_session_update(ws)

        # 启动音频播放器
        self.audio_player.start()
        print("✓ 音频播放器已启动")

        # 启动音频采集线程
        self.start_audio_capture()

    def on_message(self, ws, message):
        """收到消息时的回调"""
        try:
            data = json.loads(message)
            if self.event_handler:
                self.event_handler.handle(data)
        except json.JSONDecodeError:
            pass  # 静默处理无效 JSON
        except Exception as e:
            pass  # 静默处理其他错误

    def on_error(self, ws, error):
        """发生错误时的回调"""
        print(f"\n❌ WebSocket 错误: {error}")

    def on_close(self, ws, close_status_code, close_msg):
        """连接关闭时的回调"""
        self.is_running = False

    def start_audio_capture(self):
        """启动音频采集线程"""
        def capture_thread():
            print("✓ 音频采集已启动")

            while self.is_running:
                try:
                    # 从麦克风读取音频
                    audio_data = self.mic_stream.read(
                        CHUNK_SIZE,
                        exception_on_overflow=False
                    )

                    # 发送到服务器
                    send_audio_buffer_append(self.ws, audio_data)

                    # 控制发送速率
                    time.sleep(FRAME_DURATION)

                except Exception as e:
                    if self.is_running:
                        break

        thread = threading.Thread(target=capture_thread, daemon=True)
        thread.start()

    def setup_audio(self):
        """设置音频输入输出"""
        self.audio_input = pyaudio.PyAudio()

        # 打开麦克风
        try:
            self.mic_stream = self.audio_input.open(
                format=pyaudio.paInt16,
                channels=INPUT_CHANNELS,
                rate=INPUT_SAMPLE_RATE,
                input=True,
                frames_per_buffer=CHUNK_SIZE
            )
            print(f"✓ 麦克风已打开 ({INPUT_SAMPLE_RATE}Hz)")
        except Exception as e:
            print(f"❌ 无法打开麦克风: {e}")
            raise

        # 创建音频播放器（延迟启动）
        self.audio_player = AudioPlayer(
            sample_rate=OUTPUT_SAMPLE_RATE,
            channels=OUTPUT_CHANNELS
        )
        print(f"✓ 音频播放器已就绪 ({OUTPUT_SAMPLE_RATE}Hz)")

    def cleanup_audio(self):
        """清理音频资源"""
        if self.mic_stream:
            self.mic_stream.stop_stream()
            self.mic_stream.close()
        if self.audio_player:
            self.audio_player.stop()
        if self.audio_input:
            self.audio_input.terminate()

    def connect(self):
        """连接到服务器"""
        headers = {"Authorization": f"Bearer {API_KEY}"}

        self.ws = websocket.WebSocketApp(
            WS_URL,
            header=headers,
            on_open=self.on_open,
            on_message=self.on_message,
            on_error=self.on_error,
            on_close=self.on_close
        )

        self.is_running = True

        # 设置音频
        self.setup_audio()

        # 创建事件处理器
        self.event_handler = EventHandler(self.ws, self.audio_player)

        print("\n" + "=" * 60)
        print("🎯 对话已开始！")
        print("=" * 60)
        print("💡 使用说明:")
        print("  • 直接对着麦克风说话")
        print("  • AI 会自动检测语音起止并回复")
        print("  • 按 Ctrl+C 退出程序")
        print("=" * 60 + "\n")

        # 运行 WebSocket
        self.ws.run_forever()

    def disconnect(self):
        """断开连接"""
        self.is_running = False
        if self.ws:
            self.ws.close()
        self.cleanup_audio()


# ============================================================================
# 主程序
# ============================================================================

def main():
    """主函数"""
    print("=" * 60)
    print("🔌 GLM-Realtime DIY 示例")
    print("=" * 60)
    print(f"📍 地址: {WS_URL}")
    print(f"🎭 音色: {VOICE}")
    print(f"🌐 温度: {TEMPERATURE}")
    print("=" * 60)
    print("\n正在连接服务器...")

    client = GLMRealtimeClient()

    # 信号处理
    def signal_handler(sig, frame):
        print("\n\n👋 正在关闭连接...")
        client.disconnect()
        print("✓ 连接已关闭")
        exit(0)

    signal.signal(signal.SIGINT, signal_handler)

    try:
        client.connect()
    except KeyboardInterrupt:
        print("\n\n👋 程序被用户中断")
    except Exception as e:
        print(f"\n❌ 发生错误: {e}")
        import traceback
        traceback.print_exc()
    finally:
        client.disconnect()
        print("\n✓ 程序已退出，再见！")


if __name__ == "__main__":
    main()

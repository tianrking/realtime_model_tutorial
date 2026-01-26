#!/usr/bin/env python3
"""
StepFun Realtime API DIY 示例

阶跃星辰实时语音对话模型 - 端到端语音交互方案

依赖:
    pip install websocket-client pyaudio python-dotenv

运行:
    python stepfun_diy.py
"""

import base64
import json
import os
import queue
import signal
import threading
import time
from typing import Optional

import pyaudio
import websocket
from dotenv import load_dotenv

# ==================== 配置 ====================

load_dotenv()

# API 配置
API_KEY = os.getenv("STEPFUN_API_KEY", "")
API_URL = "wss://api.stepfun.com/v1/realtime"
MODEL = "step-1o-audio"  # 可选: step-audio-2, step-audio-2-mini, step-1o-audio

# 音频配置
INPUT_SAMPLE_RATE = 24000   # StepFun 推荐输入采样率
OUTPUT_SAMPLE_RATE = 24000  # 输出采样率
CHANNELS = 1                # 单声道
FORMAT = pyaudio.paInt16     # 16 位 PCM 格式
CHUNK_SIZE = 480            # 每次读取的音频帧数（20ms at 24kHz）

# 打印配置信息
print(f"[配置] API Key: {API_KEY[:10]}..." if len(API_KEY) > 10 else "[配置] ⚠️ 未设置 API KEY")
print(f"[配置] 模型: {MODEL}")
print(f"[配置] 采样率: {INPUT_SAMPLE_RATE}Hz")


# ==================== 音频播放器 ====================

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


# ==================== 事件处理 ====================

class EventHandler:
    """StepFun Realtime 事件处理器"""

    def __init__(self, ws, audio_player: AudioPlayer):
        self.ws = ws
        self.audio_player = audio_player
        self.current_transcript = ""
        self.current_text = ""
        self.speech_started = False
        self.response_started = False
        self.session_created = False

    def handle(self, data):
        """
        处理服务端事件

        Args:
            data: 服务端返回的 JSON 数据
        """
        event_type = data.get("type", "")

        # ============ 会话事件 ============
        if event_type == "session.created":
            print("✓ 会话已创建")
            self.session_created = True

        elif event_type == "session.updated":
            print("✓ 会话配置已更新")

        # ============ 限流事件 ============
        elif event_type == "rate_limits.updated":
            # 静默处理
            pass

        # ============ VAD 事件 ============
        elif event_type == "input_audio_buffer.speech_started":
            self.speech_started = True
            print("\n🎤 [检测到语音...]", end="", flush=True)

        elif event_type == "input_audio_buffer.speech_stopped":
            if self.speech_started:
                print(" [语音结束]")
                self.speech_started = False

        elif event_type == "input_audio_buffer.committed":
            # 静默处理
            pass

        # ============ 对话项事件 ============
        elif event_type == "conversation.item.created":
            # 静默处理
            pass

        elif event_type == "conversation.item.input_audio_transcription.completed":
            transcript = data.get("transcript", "")
            if transcript:
                print(f"\n👤 用户: {transcript}")

        # ============ 响应生命周期事件 ============
        elif event_type == "response.created":
            print("\n🤖 AI: ", end="", flush=True)
            self.current_transcript = ""
            self.current_text = ""
            self.response_started = True

        elif event_type == "response.output_item.added":
            # 静默处理
            pass

        elif event_type == "response.content_part.added":
            # 静默处理
            pass

        # ============ 文本输出事件 ============
        elif event_type == "response.text.delta":
            delta = data.get("delta", "")
            if delta:
                self.current_text += delta
                print(delta, end="", flush=True)

        elif event_type == "response.text.done":
            # 文本输出完成
            pass

        # ============ 音频转录事件 ============
        elif event_type == "response.audio_transcript.delta":
            delta = data.get("delta", "")
            if delta:
                self.current_transcript += delta
                # 如果文本模式没开启，显示转录
                if not self.current_text:
                    print(delta, end="", flush=True)

        elif event_type == "response.audio_transcript.done":
            # 转录完成
            pass

        # ============ 音频输出事件 ============
        elif event_type == "response.audio.delta":
            delta = data.get("delta", "")
            if delta and self.audio_player:
                try:
                    audio_bytes = base64_to_pcm16(delta)
                    self.audio_player.add_audio(audio_bytes)
                except Exception as e:
                    pass  # 静默处理音频错误

        elif event_type == "response.audio.done":
            # 音频输出完成
            pass

        # ============ 响应完成事件 ============
        elif event_type == "response.done":
            status = data.get("response", {}).get("status", "")
            if status == "completed":
                print()  # 换行
            elif status == "cancelled":
                print("\n[响应已取消]")
            elif status == "incomplete":
                print("\n[响应未完成]")
            self.response_started = False

        # ============ 函数调用事件 ============
        elif event_type == "response.function_call_arguments.done":
            name = data.get("name", "")
            arguments = data.get("arguments", "")
            print(f"\n🔧 函数调用: {name}({arguments})")

        # ============ 错误事件 ============
        elif event_type == "error":
            error = data.get("error", {})
            print(f"\n❌ 错误: {error.get('message', 'Unknown error')}")

        # ============ 其他事件 ============
        else:
            # 静默处理未知事件
            pass


def base64_to_pcm16(base64_audio: str) -> bytes:
    """
    将 base64 编码的音频转换为 PCM16 格式

    StepFun 返回的是 PCM16 格式的 base64 编码音频
    """
    audio_bytes = base64.b64decode(base64_audio)
    return audio_bytes


def pcm16_to_base16(pcm_data: bytes) -> str:
    """将 PCM16 数据转换为 base64 编码"""
    return base64.b64encode(pcm_data).decode('ascii')


# ==================== WebSocket 客户端 ====================

class StepFunRealtimeClient:
    """StepFun Realtime 客户端"""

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
        self.send_session_update()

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
            pass
        except Exception as e:
            pass

    def on_error(self, ws, error):
        """发生错误时的回调"""
        print(f"\n❌ WebSocket 错误: {error}")

    def on_close(self, ws, close_status_code, close_msg):
        """连接关闭时的回调"""
        self.is_running = False

    def send_session_update(self):
        """发送会话更新配置"""
        event = {
            "type": "session.update",
            "session": {
                "modalities": ["text", "audio"],
                "instructions": "你是一个友好、专业的AI助手，能够帮助用户解答各种问题。请用自然、亲切的语气回复。",
                "voice": "wenrounansheng",  # 可选: qingchunshaonv, wenrounansheng, elegantgentle-female, livelybreezy-female
                "input_audio_format": {
                    "type": "pcm16",
                    "sample_rate": INPUT_SAMPLE_RATE,
                    "channels": CHANNELS
                },
                "output_audio_format": {
                    "type": "pcm16",
                    "sample_rate": OUTPUT_SAMPLE_RATE,
                    "channels": CHANNELS
                },
                "turn_detection": {
                    "type": "server_vad",
                    "threshold": 0.5,
                    "prefix_padding_ms": 300,
                    "silence_duration_ms": 500
                }
            }
        }
        self.ws.send(json.dumps(event))

    def start_audio_capture(self):
        """启动音频采集线程"""
        def capture_thread():
            print("✓ 音频采集已启动")

            while self.is_running:
                try:
                    # 读取音频数据
                    audio_data = self.mic_stream.read(CHUNK_SIZE, exception_on_overflow=False)

                    # 转换为 base64
                    base64_audio = pcm16_to_base16(audio_data)

                    # 发送到服务器
                    event = {
                        "type": "input_audio_buffer.append",
                        "audio": base64_audio
                    }
                    self.ws.send(json.dumps(event))

                    # 控制发送速率 (20ms)
                    time.sleep(0.02)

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
                format=FORMAT,
                channels=CHANNELS,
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
            channels=CHANNELS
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
        url = f"{API_URL}?model={MODEL}"
        headers = {"Authorization": f"Bearer {API_KEY}"}

        self.ws = websocket.WebSocketApp(
            url,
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
        print("  • 可以随时打断 AI 的说话")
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


# ==================== 主程序 ====================

def main():
    """主函数"""
    # 检查配置
    if not API_KEY:
        print("❌ 请设置 STEPFUN_API_KEY 环境变量")
        print("   在 .env 文件中设置: STEPFUN_API_KEY=your-api-key")
        return

    print("\n" + "=" * 60)
    print("🔌 StepFun 端到端实时语音大模型 DIY 示例")
    print("=" * 60)
    print(f"📍 地址: {API_URL}")
    print(f"🎭 模型: {MODEL}")
    print("=" * 60 + "\n")

    print("正在连接服务器...")

    client = StepFunRealtimeClient()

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

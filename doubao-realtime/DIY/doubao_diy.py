#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
豆包端到端实时语音大模型 DIY 示例
从零开始实现完整的实时语音对话流程

核心特性：
1. 实现豆包二进制协议解析
2. 完整的事件系统处理
3. 音频采集与播放
4. 打断功能实现
5. 上下文管理

步骤：
1. 建立 WebSocket 连接
2. 发送 StartConnection 事件
3. 发送 StartSession 事件（配置会话参数）
4. 持续发送音频数据
5. 接收并处理模型响应
"""

import json
import websocket
import os
import base64
import time
import threading
import struct
import uuid
from dotenv import load_dotenv

try:
    import pyaudio
except ImportError:
    print("请安装 pyaudio: pip install pyaudio")
    exit(1)

# 加载 .env 文件
load_dotenv()

# ==================== 配置项说明 ====================
# 1. 连接地址
#    WebSocket URL: wss://openspeech.bytedance.com/api/v3/realtime/dialogue
# 2. 请求头
#    X-Api-App-ID：火山引擎控制台获取的 APP ID
#    X-Api-Access-Key：火山引擎控制台获取的 Access Token
#    X-Api-Resource-Id：固定值 "volc.speech.dialog"
#    X-Api-App-Key：固定值 "PlgvMymc7f3tQnJ6"
#    X-Api-Connect-Id：可选，用于追踪连接

# 从环境变量获取配置
APP_ID = os.getenv("DOUBAO_APP_ID") or os.getenv("APP_ID")
ACCESS_KEY = os.getenv("DOUBAO_ACCESS_KEY") or os.getenv("ACCESS_KEY")

# WebSocket 连接地址
API_URL = "wss://openspeech.bytedance.com/api/v3/realtime/dialogue"

# 请求头配置
headers = {
    "X-Api-App-ID": APP_ID,
    "X-Api-Access-Key": ACCESS_KEY,
    "X-Api-Resource-Id": "volc.speech.dialog",
    "X-Api-App-Key": "PlgvMymc7f3tQnJ6",
    "X-Api-Connect-Id": str(uuid.uuid4())
}

# 音频配置
INPUT_SAMPLE_RATE = 16000    # 输入采样率（必须为 16kHz）
OUTPUT_SAMPLE_RATE = 24000   # 输出采样率
CHANNELS = 1                 # 单声道
FORMAT = pyaudio.paInt16     # 16 位 PCM 格式
CHUNK_SIZE = 640             # 每次读取的音频帧数（20ms）

# ==================== 全局变量 ====================
# 音频输出流
audio_output = None
# 音频播放器
audio_player = None
# WebSocket 实例
ws_instance = None
# 是否正在运行
is_running = True
# 当前会话 ID
current_session_id = None
# 是否正在播放
is_playing = False
# 播放锁（用于打断）
play_lock = threading.Lock()


# ==================== 二进制协议工具函数 ====================

class MessageType:
    """消息类型常量"""
    CLIENT_REQUEST = 0b0001      # 客户端请求（文本事件）
    SERVER_RESPONSE = 0b1001     # 服务端响应（文本事件）
    AUDIO_REQUEST = 0b0010       # 音频请求
    AUDIO_RESPONSE = 0b1011      # 音频响应
    ERROR = 0b1111               # 错误事件


class Serialization:
    """序列化方式"""
    RAW = 0b0000     # 原始二进制
    JSON = 0b0001    # JSON


class EventID:
    """事件 ID 常量"""
    # 客户端事件
    START_CONNECTION = 1
    FINISH_CONNECTION = 2
    START_SESSION = 100
    FINISH_SESSION = 102
    TASK_REQUEST = 200
    SAY_HELLO = 300
    CHAT_TTS_TEXT = 500
    CHAT_TEXT_QUERY = 501
    CHAT_RAG_TEXT = 502
    CONVERSATION_CREATE = 510
    CONVERSATION_UPDATE = 511
    CONVERSATION_RETRIEVE = 512
    CONVERSATION_DELETE = 514

    # 服务端事件
    CONNECTION_STARTED = 50
    CONNECTION_FAILED = 51
    CONNECTION_FINISHED = 52
    SESSION_STARTED = 150
    SESSION_FAILED = 153
    SESSION_FINISHED = 152
    USAGE_RESPONSE = 154
    TTS_SENTENCE_START = 350
    TTS_SENTENCE_END = 351
    TTS_RESPONSE = 352
    TTS_ENDED = 359
    ASR_INFO = 450
    ASR_RESPONSE = 451
    ASR_ENDED = 459
    CHAT_RESPONSE = 550
    CHAT_ENDED = 559
    DIALOG_COMMON_ERROR = 599


def build_binary_frame(event_id, payload, session_id=None, sequence=0, is_audio=False):
    """
    构造二进制协议帧

    Args:
        event_id: 事件 ID
        payload: 负载内容（bytes 或 dict）
        session_id: 会话 ID（可选）
        sequence: 序列号（可选）
        is_audio: 是否为音频数据

    Returns:
        bytes: 完整的二进制帧
    """
    # 判断消息类型
    if is_audio:
        message_type = MessageType.AUDIO_REQUEST
        serialization = Serialization.RAW
    else:
        message_type = MessageType.CLIENT_REQUEST
        serialization = Serialization.JSON

    # 序列化 payload
    if isinstance(payload, dict):
        payload_bytes = json.dumps(payload, ensure_ascii=False).encode('utf-8')
    else:
        payload_bytes = payload

    # 构建 Header (4 bytes)
    # Byte 0: Protocol Version=0b0001, Header Size=0b0001 → 0x11
    # Byte 1: Message Type, Flags=0b0100 (携带event) → 动态计算
    # Byte 2: Serialization, Compression=0b0000 → 动态计算
    # Byte 3: Reserved → 0x00

    byte_0 = 0x11  # 版本和头大小

    # Byte 1: Message Type (4bit) | Flags (4bit)
    flags = 0b0100  # 携带 event_id
    byte_1 = (message_type << 4) | flags

    # Byte 2: Serialization (4bit) | Compression (4bit)
    compression = 0b0000  # 无压缩
    byte_2 = (serialization << 4) | compression

    byte_3 = 0x00  # 保留

    header = bytes([byte_0, byte_1, byte_2, byte_3])

    # 构建 Optional 字段
    optional_parts = []

    # sequence (4 bytes) - 可选
    if sequence > 0:
        optional_parts.append(struct.pack('<i', sequence))

    # event_id (4 bytes) - 必须携带
    optional_parts.append(struct.pack('<i', event_id))

    # connect_id - 仅 StartConnection 事件携带
    # session_id (4 bytes length + session_id) - Session 类事件携带
    if session_id:
        session_id_bytes = session_id.encode('utf-8')
        optional_parts.append(struct.pack('<i', len(session_id_bytes)))
        optional_parts.append(session_id_bytes)

    optional = b''.join(optional_parts)

    # Payload Size (4 bytes)
    payload_size = struct.pack('<i', len(payload_bytes))

    # 完整帧
    frame = header + optional + payload_size + payload_bytes

    return frame


def parse_binary_frame(data):
    """
    解析二进制协议帧

    Args:
        data: 接收到的二进制数据

    Returns:
        dict: 解析后的数据
    """
    if len(data) < 4:
        return None

    # 解析 Header
    byte_0, byte_1, byte_2, byte_3 = data[0], data[1], data[2], data[3]

    protocol_version = (byte_0 >> 4) & 0x0F
    header_size = byte_0 & 0x0F
    message_type = (byte_1 >> 4) & 0x0F
    flags = byte_1 & 0x0F
    serialization = (byte_2 >> 4) & 0x0F
    compression = byte_2 & 0x0F

    result = {
        'protocol_version': protocol_version,
        'message_type': message_type,
        'serialization': serialization,
        'compression': compression,
        'flags': flags
    }

    offset = 4

    # 解析 Optional 字段
    if flags & 0b0001:  # code
        result['error_code'] = struct.unpack('<i', data[offset:offset+4])[0]
        offset += 4

    if flags & 0b0010:  # sequence
        result['sequence'] = struct.unpack('<i', data[offset:offset+4])[0]
        offset += 4

    if flags & 0b0100:  # event_id
        result['event_id'] = struct.unpack('<i', data[offset:offset+4])[0]
        offset += 4

    if flags & 0b1000:  # connect_id
        connect_id_size = struct.unpack('<i', data[offset:offset+4])[0]
        offset += 4
        result['connect_id'] = data[offset:offset+connect_id_size].decode('utf-8')
        offset += connect_id_size

    # session_id (需要根据事件类型判断)
    event_id = result.get('event_id', 0)
    if event_id in [EventID.SESSION_STARTED, EventID.SESSION_FAILED, EventID.SESSION_FINISHED,
                    EventID.TTS_SENTENCE_START, EventID.TTS_SENTENCE_END, EventID.TTS_RESPONSE,
                    EventID.TTS_ENDED, EventID.ASR_INFO, EventID.ASR_RESPONSE, EventID.ASR_ENDED,
                    EventID.CHAT_RESPONSE, EventID.CHAT_ENDED]:
        session_id_size = struct.unpack('<i', data[offset:offset+4])[0]
        offset += 4
        result['session_id'] = data[offset:offset+session_id_size].decode('utf-8')
        offset += session_id_size

    # Payload Size
    if len(data) < offset + 4:
        return result

    payload_size = struct.unpack('<i', data[offset:offset+4])[0]
    offset += 4

    # Payload
    if len(data) >= offset + payload_size:
        payload_data = data[offset:offset+payload_size]

        if serialization == Serialization.JSON and message_type == MessageType.SERVER_RESPONSE:
            try:
                result['payload'] = json.loads(payload_data.decode('utf-8'))
            except:
                result['payload'] = payload_data.decode('utf-8', errors='ignore')
        else:
            result['payload'] = payload_data

    return result


# ==================== 事件发送函数 ====================

def send_start_connection(ws):
    """发送 StartConnection 事件"""
    frame = build_binary_frame(EventID.START_CONNECTION, {})
    ws.send(frame, websocket.ABNF.OPCODE_BINARY)
    print("✓ 已发送 StartConnection 事件")


def send_start_session(ws, bot_name="豆包", system_role="", speaking_style="",
                       dialog_id="", model="O"):
    """
    发送 StartSession 事件

    Args:
        ws: WebSocket 实例
        bot_name: 机器人名称
        system_role: 系统角色设定
        speaking_style: 说话风格
        dialog_id: 对话 ID（用于接续历史）
        model: 模型版本 (O, SC, 1.2.1.0, 2.2.0.0)
    """
    global current_session_id
    current_session_id = str(uuid.uuid4())

    payload = {
        "asr": {
            "extra": {
                "end_smooth_window_ms": 1500,  # 判断用户停止说话的时间
                "enable_custom_vad": False,
                "enable_asr_twopass": False
            }
        },
        "dialog": {
            "bot_name": bot_name,
            "system_role": system_role,
            "speaking_style": speaking_style,
            "dialog_id": dialog_id,
            "extra": {
                "strict_audit": True,
                "enable_volc_websearch": False,
                "input_mod": "keep_alive",  # 麦克风静音时保活
                "model": model
            }
        }
    }

    frame = build_binary_frame(EventID.START_SESSION, payload, session_id=current_session_id)
    ws.send(frame, websocket.ABNF.OPCODE_BINARY)
    print(f"✓ 已发送 StartSession 事件 (model={model}, bot_name={bot_name})")


def send_finish_session(ws):
    """发送 FinishSession 事件"""
    frame = build_binary_frame(EventID.FINISH_SESSION, {}, session_id=current_session_id)
    ws.send(frame, websocket.ABNF.OPCODE_BINARY)
    print("✓ 已发送 FinishSession 事件")


def send_audio_data(ws, audio_data):
    """
    发送音频数据

    Args:
        ws: WebSocket 实例
        audio_data: PCM 音频数据 (bytes)
    """
    frame = build_binary_frame(EventID.TASK_REQUEST, audio_data, is_audio=True)
    ws.send(frame, websocket.ABNF.OPCODE_BINARY)


def send_chat_tts_text(ws, text, start=False, end=False):
    """
    发送 ChatTTSText 事件（文本合成音频）

    Args:
        ws: WebSocket 实例
        text: 待合成文本
        start: 是否为第一包
        end: 是否为最后一包
    """
    payload = {
        "start": start,
        "content": text,
        "end": end
    }
    frame = build_binary_frame(EventID.CHAT_TTS_TEXT, payload, session_id=current_session_id)
    ws.send(frame, websocket.ABNF.OPCODE_BINARY)


# ==================== 音频播放器 ====================

class AudioPlayer:
    """音频播放器，支持打断"""

    def __init__(self):
        self.playing = False
        self.interrupted = False
        self.buffer = []
        self.lock = threading.Lock()

    def start_playing(self):
        """开始播放"""
        with self.lock:
            self.playing = True
            self.interrupted = False
            self.buffer.clear()

    def stop_playing(self):
        """停止播放（打断）"""
        with self.lock:
            self.playing = False
            self.interrupted = True
            self.buffer.clear()

    def add_audio(self, audio_data):
        """添加音频到缓冲区"""
        with self.lock:
            if self.playing and not self.interrupted:
                self.buffer.append(audio_data)

    def play_buffer(self, stream):
        """播放缓冲区中的音频"""
        with self.lock:
            while self.buffer and self.playing and not self.interrupted:
                audio_data = self.buffer.pop(0)
                stream.write(audio_data)


# 全局音频播放器实例
player = AudioPlayer()


# ==================== 事件处理函数 ====================

def handle_event(data):
    """
    处理服务端返回的各类事件

    Args:
        data: 解析后的数据
    """
    event_id = data.get('event_id', 0)
    payload = data.get('payload', {})

    # ============ 连接类事件 ============
    if event_id == EventID.CONNECTION_STARTED:
        print("✓ 连接已建立")

    elif event_id == EventID.CONNECTION_FAILED:
        error = payload.get('error', '未知错误')
        print(f"❌ 连接失败: {error}")

    elif event_id == EventID.CONNECTION_FINISHED:
        print("✓ 连接已关闭")

    # ============ 会话类事件 ============
    elif event_id == EventID.SESSION_STARTED:
        dialog_id = payload.get('dialog_id', '')
        print(f"✓ 会话已创建 (dialog_id={dialog_id})")

    elif event_id == EventID.SESSION_FAILED:
        error = payload.get('error', '未知错误')
        print(f"❌ 会话失败: {error}")

    elif event_id == EventID.SESSION_FINISHED:
        print("✓ 会话已结束")

    elif event_id == EventID.USAGE_RESPONSE:
        usage = payload.get('usage', {})
        print(f"📊 用量统计: {usage}")

    # ============ ASR 事件 ============
    elif event_id == EventID.ASR_INFO:
        # 检测到用户开始说话，打断当前播放
        print("\n🎤 [用户开始说话...]", end='', flush=True)
        player.stop_playing()  # 打断播放

    elif event_id == EventID.ASR_RESPONSE:
        results = payload.get('results', [])
        if results:
            text = results[0].get('text', '')
            is_interim = results[0].get('is_interim', False)
            if text:
                print(f"\r👤 用户: {text}", end='', flush=True)

    elif event_id == EventID.ASR_ENDED:
        print()  # 换行

    # ============ TTS 事件 ============
    elif event_id == EventID.TTS_SENTENCE_START:
        tts_type = payload.get('tts_type', 'default')
        text = payload.get('text', '')

        type_map = {
            'audit_content_risky': '🔒 审核音频',
            'chat_tts_text': '📝 文本合成',
            'network': '🌐 联网搜索',
            'external_rag': '📚 外部RAG',
            'sing': '🎵 唱歌',
            'default': '💬 闲聊'
        }

        type_label = type_map.get(tts_type, tts_type)
        print(f"\n{type_label}: {text}")

    elif event_id == EventID.TTS_RESPONSE:
        # 音频数据
        global audio_output
        if audio_output:
            player.add_audio(payload)

    elif event_id == EventID.TTS_ENDED:
        # 播放缓冲区剩余音频
        global audio_output
        if audio_output:
            player.play_buffer(audio_output)

    # ============ Chat 事件 ============
    elif event_id == EventID.CHAT_RESPONSE:
        content = payload.get('content', '')
        print(f"🤖 AI: {content}", end='', flush=True)

    elif event_id == EventID.CHAT_ENDED:
        print()  # 换行

    # ============ 错误事件 ============
    elif data.get('message_type') == MessageType.ERROR:
        error_code = data.get('error_code', 0)
        error_msg = payload if isinstance(payload, str) else str(payload)
        print(f"\n❌ 错误 ({error_code}): {error_msg}")

    # ============ 其他事件 ============
    else:
        print(f"\n[其他事件] ID={event_id}: {json.dumps(payload, indent=2, ensure_ascii=False)}")


# ==================== WebSocket 回调函数 ====================

def on_open(ws):
    """
    连接建立成功时的回调函数
    """
    global ws_instance
    ws_instance = ws
    print(f"✓ 已连接到服务器: {API_URL}")

    # 发送 StartConnection 事件
    send_start_connection(ws)

    # 等待连接建立
    time.sleep(0.5)

    # 发送 StartSession 事件
    send_start_session(
        ws,
        bot_name="豆包",
        system_role="你是一个友好、专业的AI助手，能够帮助用户解答各种问题。",
        speaking_style="亲切自然",
        model="O"  # 可选: O, SC, 1.2.1.0, 2.2.0.0
    )


def on_message(ws, message):
    """
    接收到服务器消息时的回调函数

    Args:
        ws: WebSocket 实例
        message: 服务器发送的消息（bytes）
    """
    try:
        # 解析二进制帧
        data = parse_binary_frame(message)

        if data:
            handle_event(data)

    except Exception as e:
        print(f"\n消息处理错误: {e}")


def on_error(ws, error):
    """发生错误时的回调函数"""
    print(f"\n错误: {error}")


def on_close(ws, close_status_code, close_msg):
    """连接关闭时的回调函数"""
    global is_running
    is_running = False
    print("\n✓ 连接已关闭")


# ==================== 音频采集线程 ====================

def audio_capture_thread(mic, ws):
    """
    音频采集线程

    Args:
        mic: PyAudio 输入流
        ws: WebSocket 实例
    """
    print("\n" + "=" * 60)
    print("🎯 对话已开始！")
    print("=" * 60)
    print("💡 使用说明:")
    print("  • 直接对着麦克风说话")
    print("  • AI 会自动检测语音起止并回复")
    print("  • 可以随时打断 AI 的说话")
    print("  • 按 Ctrl+C 退出程序")
    print("=" * 60 + "\n")

    while is_running:
        try:
            # 从麦克风读取音频数据（20ms）
            audio_data = mic.read(CHUNK_SIZE, exception_on_overflow=False)

            # 发送音频到服务器
            send_audio_data(ws, audio_data)

            # 休眠 20ms，保持实时性
            time.sleep(0.02)

        except Exception as e:
            if is_running:
                print(f"\n音频采集错误: {e}")
            break


# ==================== 主程序 ====================

def main():
    """主函数入口"""
    global audio_output, is_running

    # 检查配置
    if not APP_ID or APP_ID == "your-app-id":
        print("❌ 请设置有效的 DOUBAO_APP_ID 环境变量")
        print("   export DOUBAO_APP_ID='your-app-id'")
        print("   export DOUBAO_ACCESS_KEY='your-access-key'")
        return

    if not ACCESS_KEY or ACCESS_KEY == "your-access-key":
        print("❌ 请设置有效的 DOUBAO_ACCESS_KEY 环境变量")
        print("   export DOUBAO_ACCESS_KEY='your-access-key'")
        return

    # 初始化 PyAudio
    try:
        pya = pyaudio.PyAudio()
    except Exception as e:
        print(f"❌ 音频设备初始化失败: {e}")
        return

    # 创建 WebSocket 连接
    ws = websocket.WebSocketApp(
        API_URL,
        header=headers,
        on_open=on_open,
        on_message=on_message,
        on_error=on_error,
        on_close=on_close
    )

    # 在独立线程中运行 WebSocket
    ws_thread = threading.Thread(target=ws.run_forever, daemon=False)
    ws_thread.start()

    # 等待连接建立
    time.sleep(2)

    # 初始化音频输出流
    try:
        audio_output = pya.open(
            format=FORMAT,
            channels=CHANNELS,
            rate=OUTPUT_SAMPLE_RATE,
            output=True
        )
    except Exception as e:
        print(f"❌ 音频输出设备初始化失败: {e}")
        return

    # 初始化音频输入流（麦克风）
    try:
        mic = pya.open(
            format=FORMAT,
            channels=CHANNELS,
            rate=INPUT_SAMPLE_RATE,
            input=True
        )
    except Exception as e:
        print(f"❌ 麦克风初始化失败: {e}")
        return

    # 启动音频采集线程
    capture_thread = threading.Thread(
        target=audio_capture_thread,
        args=(mic, ws),
        daemon=True
    )
    capture_thread.start()

    # 主线程等待，直到用户中断
    try:
        while is_running:
            time.sleep(0.1)
    except KeyboardInterrupt:
        print("\n\n👋 正在关闭连接...")
    finally:
        # 清理资源
        is_running = False
        send_finish_session(ws)
        time.sleep(0.5)
        ws.close()
        mic.close()
        if audio_output:
            audio_output.close()
        pya.terminate()
        print("✓ 程序已退出，再见！")


if __name__ == '__main__':
    print("=" * 60)
    print("🔌 豆包端到端实时语音大模型 DIY 示例")
    print("=" * 60)
    print(f"📍 地址: {API_URL}")
    print(f"🎭 模型: O (精品音色)")
    print("=" * 60)
    print("\n正在连接服务器...\n")

    main()

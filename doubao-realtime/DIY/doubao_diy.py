#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
豆包端到端实时语音大模型 DIY 示例
从零开始实现完整的实时语音对话流程

核心特性：
1. 实现豆包二进制协议解析（使用正确的 big-endian 字节序）
2. Gzip 压缩支持
3. 完整的事件系统处理
4. 音频采集与播放
5. 打断功能实现
6. 上下文管理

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
import gzip
import time
import threading
import uuid
import base64
import hmac
import hashlib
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
ACCESS_TOKEN = os.getenv("DOUBAO_ACCESS_TOKEN") or os.getenv("DOUBAO_ACCESS_KEY") or os.getenv("ACCESS_KEY")
SECRET_KEY = os.getenv("DOUBAO_SECRET_KEY") or os.getenv("SECRET_KEY")

# 验证配置
if not APP_ID or not ACCESS_TOKEN:
    print("❌ 错误: 请设置 DOUBAO_APP_ID 和 DOUBAO_ACCESS_TOKEN 环境变量")
    print("   在 .env 文件中配置:")
    print("   DOUBAO_APP_ID=your_app_id")
    print("   DOUBAO_ACCESS_TOKEN=your_access_token")
    exit(1)

print(f"[配置] APP_ID: {APP_ID}")
print(f"[配置] ACCESS_TOKEN: {ACCESS_TOKEN[:10]}...{ACCESS_TOKEN[-6:]}")

# WebSocket 连接地址
API_URL = "wss://openspeech.bytedance.com/api/v3/realtime/dialogue"

# 请求头配置
headers = {
    "X-Api-App-ID": APP_ID,
    "X-Api-Access-Key": ACCESS_TOKEN,
    "X-Api-Resource-Id": "volc.speech.dialog",
    "X-Api-App-Key": "PlgvMymc7f3tQnJ6",
    "X-Api-Connect-Id": str(uuid.uuid4())
}

# 如果有 Secret Key，添加签名认证（火山引擎标准）
if SECRET_KEY:
    import hmac
    import hashlib
    timestamp = str(int(time.time()))
    nonce = str(uuid.uuid4())
    sign_str = f"{APP_ID}{ACCESS_TOKEN}{timestamp}{nonce}"
    signature = base64.b64encode(hmac.new(
        SECRET_KEY.encode('utf-8'),
        sign_str.encode('utf-8'),
        hashlib.sha256
    ).digest()).decode('utf-8')
    headers["X-Api-Signature"] = signature
    headers["X-Api-Timestamp"] = timestamp
    headers["X-Api-Nonce"] = nonce
    print(f"[配置] 已启用签名认证")

# 音频配置
INPUT_SAMPLE_RATE = 16000    # 输入采样率（必须为 16kHz）
OUTPUT_SAMPLE_RATE = 24000   # 输出采样率
CHANNELS = 1                 # 单声道
FORMAT = pyaudio.paInt16     # 16 位 PCM 格式
CHUNK_SIZE = 3200            # 每次读取的音频帧数（100ms at 16kHz，官方推荐）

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
# 连接是否已建立
connection_established = False
# 是否正在 TTS 响应中（用于避免重复打印 AI 标签）
in_tts_response = False


# ==================== 二进制协议常量 ====================

# 协议版本和头部大小
PROTOCOL_VERSION = 0b0001
DEFAULT_HEADER_SIZE = 0b0001

# 消息类型
CLIENT_FULL_REQUEST = 0b0001       # 客户端完整请求（JSON 文本事件）
CLIENT_AUDIO_ONLY_REQUEST = 0b0010 # 客户端音频请求
SERVER_FULL_RESPONSE = 0b1001      # 服务端完整响应
SERVER_ACK = 0b1011                # 服务端 ACK
SERVER_ERROR_RESPONSE = 0b1111     # 服务端错误响应

# 消息类型特定标志
NO_SEQUENCE = 0b0000      # 无序列号
MSG_WITH_EVENT = 0b0100   # 携带事件 ID

# 序列化方式
NO_SERIALIZATION = 0b0000
JSON = 0b0001
THRIFT = 0b0011
CUSTOM_TYPE = 0b1111

# 压缩方式
NO_COMPRESSION = 0b0000
GZIP = 0b0001
CUSTOM_COMPRESSION = 0b1111


# ==================== 事件 ID 常量 ====================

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


# ==================== 二进制协议工具函数 ====================

def generate_header(
    message_type=CLIENT_FULL_REQUEST,
    message_type_specific_flags=MSG_WITH_EVENT,
    serial_method=JSON,
    compression_type=GZIP
):
    """
    生成协议头部（4 字节）

    格式：
    - Byte 0: protocol_version(4 bits) + header_size(4 bits)
    - Byte 1: message_type(4 bits) + flags(4 bits)
    - Byte 2: serialization(4 bits) + compression(4 bits)
    - Byte 3: reserved(8 bits)
    """
    header = bytearray()
    header.append((PROTOCOL_VERSION << 4) | DEFAULT_HEADER_SIZE)
    header.append((message_type << 4) | message_type_specific_flags)
    header.append((serial_method << 4) | compression_type)
    header.append(0x00)  # reserved
    return bytes(header)


def parse_response(res):
    """
    解析服务端响应

    格式：
    - Header (4 bytes)
    - [Optional 4 bytes] sequence (如果 flags 包含序列号)
    - [Optional 4 bytes] event_id (如果 flags 包含事件)
    - [Optional 4 bytes + N bytes] session_id (对于特定事件)
    - Payload size (4 bytes)
    - Payload data
    """
    if isinstance(res, str):
        return {}

    protocol_version = res[0] >> 4
    header_size = res[0] & 0x0f
    message_type = res[1] >> 4
    message_type_specific_flags = res[1] & 0x0f
    serialization_method = res[2] >> 4
    message_compression = res[2] & 0x0f

    result = {
        'protocol_version': protocol_version,
        'header_size': header_size,
        'message_type': message_type,
        'flags': message_type_specific_flags,
        'serialization': serialization_method,
        'compression': message_compression
    }

    payload = res[header_size * 4:]
    payload_msg = None
    payload_size = 0
    start = 0

    # 处理序列号（如果存在）
    if message_type_specific_flags & 0b0001:
        result['seq'] = int.from_bytes(payload[start:start+4], "big", signed=False)
        start += 4

    # 处理事件 ID（如果存在）
    if message_type_specific_flags & MSG_WITH_EVENT:
        result['event_id'] = int.from_bytes(payload[start:start+4], "big", signed=False)
        start += 4

    # 处理 session_id（对于特定事件类型）
    event_id = result.get('event_id', 0)
    if event_id in [EventID.SESSION_STARTED, EventID.SESSION_FAILED, EventID.SESSION_FINISHED,
                    EventID.TTS_SENTENCE_START, EventID.TTS_SENTENCE_END, EventID.TTS_RESPONSE,
                    EventID.TTS_ENDED, EventID.ASR_INFO, EventID.ASR_RESPONSE, EventID.ASR_ENDED,
                    EventID.CHAT_RESPONSE, EventID.CHAT_ENDED]:
        session_id_size = int.from_bytes(payload[start:start+4], "big", signed=True)
        session_id = payload[start+4:start+4+session_id_size]
        result['session_id'] = str(session_id, 'utf-8')
        start += 4 + session_id_size

    # 对于错误响应
    if message_type == SERVER_ERROR_RESPONSE:
        error_code = int.from_bytes(payload[start:start+4], "big", signed=False)
        result['error_code'] = error_code
        start += 4
        payload_size = int.from_bytes(payload[start:start+4], "big", signed=False)
        start += 4
        payload_msg = payload[start:start+payload_size]
    else:
        # 常规响应
        if len(payload) >= start + 4:
            payload_size = int.from_bytes(payload[start:start+4], "big", signed=False)
            start += 4
            if payload_size > 0:
                payload_msg = payload[start:start+payload_size]
            else:
                payload_msg = b''
        else:
            payload_msg = b''

    # 解压缩（只在有数据且需要压缩时）
    if payload_msg and len(payload_msg) > 0 and message_compression == GZIP:
        try:
            payload_msg = gzip.decompress(payload_msg)
        except:
            payload_msg = payload_msg  # 如果解压失败，使用原始数据

    # 反序列化
    if payload_msg and len(payload_msg) > 0:
        if serialization_method == JSON:
            try:
                result['payload'] = json.loads(payload_msg.decode('utf-8'))
            except:
                result['payload'] = payload_msg.decode('utf-8', errors='ignore')
        elif serialization_method != NO_SERIALIZATION:
            result['payload'] = payload_msg.decode('utf-8')
        else:
            result['payload'] = payload_msg
    else:
        result['payload'] = {}

    return result


def build_request(event_id, payload_dict, session_id=None, is_audio=False):
    """
    构造请求帧（使用 big-endian 字节序和 gzip 压缩）

    Args:
        event_id: 事件 ID
        payload_dict: payload 字典
        session_id: 会话 ID（可选）
        is_audio: 是否为音频数据

    Returns:
        bytes: 完整的二进制帧
    """
    # 选择消息类型
    if is_audio:
        message_type = CLIENT_AUDIO_ONLY_REQUEST
        serial_method = NO_SERIALIZATION
    else:
        message_type = CLIENT_FULL_REQUEST
        serial_method = JSON

    # 序列化 payload
    if is_audio:
        payload_bytes = payload_dict  # audio data is already bytes
    else:
        payload_json = json.dumps(payload_dict, ensure_ascii=False)
        payload_bytes = payload_json.encode('utf-8')

    # Gzip 压缩
    payload_bytes = gzip.compress(payload_bytes)

    # 构建请求
    request = bytearray(generate_header(
        message_type=message_type,
        serial_method=serial_method,
        compression_type=GZIP
    ))

    # 添加事件 ID（big-endian）
    request.extend(event_id.to_bytes(4, 'big'))

    # 添加 session_id（如果提供）
    if session_id:
        session_id_bytes = session_id.encode('utf-8')
        request.extend(len(session_id_bytes).to_bytes(4, 'big'))
        request.extend(session_id_bytes)

    # 添加 payload size（big-endian）和 payload
    request.extend(len(payload_bytes).to_bytes(4, 'big'))
    request.extend(payload_bytes)

    return bytes(request)


# ==================== 事件发送函数 ====================

def send_start_connection(ws):
    """发送 StartConnection 事件"""
    request = build_request(EventID.START_CONNECTION, {})
    ws.send(request, websocket.ABNF.OPCODE_BINARY)
    print("✓ 已发送 StartConnection 事件")


def send_start_session(ws, bot_name="豆包", system_role="", speaking_style="",
                       dialog_id="", model="O", speaker="zh_male_yunzhou_jupiter_bigtts"):
    """
    发送 StartSession 事件

    Args:
        ws: WebSocket 实例
        bot_name: 机器人名称
        system_role: 系统角色设定
        speaking_style: 说话风格
        dialog_id: 对话 ID（用于接续历史）
        model: 模型版本 (O, SC, 1.2.1.0, 2.2.0.0)
        speaker: 音色选择
    """
    global current_session_id
    current_session_id = str(uuid.uuid4())

    payload = {
        "asr": {
            "extra": {
                "end_smooth_window_ms": 1500,
            }
        },
        "tts": {
            "speaker": speaker,
            "audio_config": {
                "channel": 1,
                "format": "pcm",
                "sample_rate": OUTPUT_SAMPLE_RATE
            }
        },
        "dialog": {
            "bot_name": bot_name,
            "extra": {
                "recv_timeout": 10,
                "input_mod": "audio"
            }
        }
    }

    # 添加可选字段
    if system_role:
        payload["dialog"]["system_role"] = system_role
    if speaking_style:
        payload["dialog"]["speaking_style"] = speaking_style
    if dialog_id:
        payload["dialog"]["dialog_id"] = dialog_id
    if model:
        payload["dialog"]["extra"]["model"] = model

    request = build_request(EventID.START_SESSION, payload, session_id=current_session_id)
    ws.send(request, websocket.ABNF.OPCODE_BINARY)
    print(f"✓ 已发送 StartSession 事件 (model={model}, bot_name={bot_name}, speaker={speaker})")


def send_finish_session(ws):
    """发送 FinishSession 事件"""
    request = build_request(EventID.FINISH_SESSION, {}, session_id=current_session_id)
    ws.send(request, websocket.ABNF.OPCODE_BINARY)
    print("✓ 已发送 FinishSession 事件")


def send_audio_data(ws, audio_data):
    """
    发送音频数据

    Args:
        ws: WebSocket 实例
        audio_data: PCM 音频数据 (bytes)
    """
    request = build_request(EventID.TASK_REQUEST, audio_data,
                           session_id=current_session_id, is_audio=True)
    ws.send(request, websocket.ABNF.OPCODE_BINARY)


def send_finish_connection(ws):
    """发送 FinishConnection 事件"""
    request = build_request(EventID.FINISH_CONNECTION, {})
    ws.send(request, websocket.ABNF.OPCODE_BINARY)
    print("✓ 已发送 FinishConnection 事件")


# ==================== 音频播放器 ====================

class AudioPlayer:
    """简单的音频播放器"""

    def __init__(self):
        self.buffer = []
        self.lock = threading.Lock()
        self.is_playing = False

    def add_audio(self, audio_data):
        """添加音频到缓冲区"""
        with self.lock:
            self.buffer.append(audio_data)

    def stop_playing(self):
        """停止播放（打断）"""
        with self.lock:
            self.buffer.clear()
            self.is_playing = False

    def play_buffer(self, stream):
        """播放缓冲区中的音频"""
        with self.lock:
            self.is_playing = True
            for audio_data in self.buffer:
                if not self.is_playing:
                    break
                stream.write(audio_data)
            self.buffer.clear()
            self.is_playing = False


# 全局音频播放器实例
player = AudioPlayer()


# ==================== 事件处理函数 ====================

def handle_event(data):
    """
    处理服务端返回的各类事件

    Args:
        data: 解析后的数据
    """
    global audio_output, ws_instance, in_tts_response

    event_id = data.get('event_id', 0)
    message_type = data.get('message_type', 0)
    payload = data.get('payload', {})

    # 如果 payload 是字符串（某些事件返回 JSON 字符串），尝试解析为字典
    if isinstance(payload, str) and payload:
        try:
            payload = json.loads(payload)
        except:
            payload = {}

    # 错误响应
    if message_type == SERVER_ERROR_RESPONSE:
        error_code = data.get('error_code', 0)
        error_msg = payload if isinstance(payload, str) else str(payload)
        print(f"\n❌ 服务器错误 ({error_code}): {error_msg}")
        return

    # 如果没有事件 ID，跳过
    if event_id == 0:
        return

    # ============ 连接类事件 ============
    if event_id == EventID.CONNECTION_STARTED:
        global connection_established
        connection_established = True
        print("✓ 连接已建立")
        # 收到 CONNECTION_STARTED 后立即发送 StartSession
        if ws_instance:
            send_start_session(
                ws_instance,
                bot_name="豆包",
                system_role="你是一个友好、专业的AI助手，能够帮助用户解答各种问题。",
                speaking_style="亲切自然",
                model="O",
                speaker="zh_male_yunzhou_jupiter_bigtts"
            )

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
        player.stop_playing()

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
        in_tts_response = True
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
        # 音频数据（PCM 格式）
        if audio_output:
            player.add_audio(payload)

    elif event_id == EventID.TTS_SENTENCE_END:
        in_tts_response = False
        # TTS 句子结束，静默处理（payload 包含 question_id 和 reply_id）

    elif event_id == EventID.TTS_ENDED:
        in_tts_response = False
        # 播放缓冲区剩余音频
        if audio_output:
            player.play_buffer(audio_output)

    # ============ Chat 事件 ============
    elif event_id == EventID.CHAT_RESPONSE:
        content = payload.get('content', '')
        # 只有在非 TTS 响应时才打印 "🤖 AI:" 前缀
        # TTS 响应时，TTS_SENTENCE_START 已经打印了类型标签
        if in_tts_response:
            print(f"{content}", end='', flush=True)
        else:
            print(f"🤖 AI: {content}", end='', flush=True)

    elif event_id == EventID.CHAT_ENDED:
        print()  # 换行

    # ============ 其他事件 ============
    else:
        print(f"\n[其他事件] ID={event_id}: {json.dumps(payload, indent=2, ensure_ascii=False)}")


# ==================== WebSocket 回调函数 ====================

def on_open(ws):
    """
    连接建立成功时的回调函数
    """
    global ws_instance, connection_established, is_running
    ws_instance = ws
    connection_established = False
    is_running = True
    print(f"✓ 已连接到服务器: {API_URL}")

    # 发送 StartConnection 事件
    send_start_connection(ws)

    # 注意：不要在这里立即发送 StartSession
    # 等待收到 CONNECTION_STARTED 响应后再发送


def on_message(ws, message):
    """
    接收到服务器消息时的回调函数

    Args:
        ws: WebSocket 实例
        message: 服务器发送的消息（bytes）
    """
    try:
        # 解析二进制响应
        data = parse_response(message)

        if data:
            handle_event(data)
    except Exception as e:
        print(f"\n消息处理错误: {e}")
        import traceback
        traceback.print_exc()


def on_error(ws, error):
    """发生错误时的回调函数"""
    print(f"\n❌ WebSocket 错误: {error}")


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
        mic: 麦克风输入流
        ws: WebSocket 连接
    """
    print("✓ 音频采集已启动")

    while is_running:
        try:
            # 从麦克风读取音频
            audio_data = mic.read(CHUNK_SIZE, exception_on_overflow=False)

            # 发送到服务器
            send_audio_data(ws, audio_data)

            # 控制发送速率（100ms）
            time.sleep(0.1)

        except Exception as e:
            if is_running:
                break


# ==================== 主程序 ====================

def main():
    """主函数"""
    global audio_output, is_running

    # 检查配置
    if not APP_ID or APP_ID == "your-app-id":
        print("❌ 请设置有效的 DOUBAO_APP_ID 环境变量")
        print("   在 .env 文件中设置: DOUBAO_APP_ID=your-app-id")
        return

    if not ACCESS_TOKEN or ACCESS_TOKEN == "your-access-token":
        print("❌ 请设置有效的 DOUBAO_ACCESS_TOKEN 环境变量")
        print("   在 .env 文件中设置: DOUBAO_ACCESS_TOKEN=your-access-token")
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
    def run_ws():
        try:
            ws.run_forever(
                ping_interval=30,
                ping_timeout=10
            )
        except Exception as e:
            print(f"❌ WebSocket 运行错误: {e}")

    print("正在建立 WebSocket 连接...")
    ws_thread = threading.Thread(target=run_ws, daemon=False)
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
            input=True,
            frames_per_buffer=CHUNK_SIZE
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
    print("\n" + "=" * 60)
    print("🎯 对话已开始！")
    print("=" * 60)
    print("💡 使用说明:")
    print("  • 直接对着麦克风说话")
    print("  • AI 会自动检测语音起止并回复")
    print("  • 可以随时打断 AI 的说话")
    print("  • 按 Ctrl+C 退出程序")
    print("=" * 60 + "\n")

    try:
        while is_running:
            time.sleep(0.1)
    except KeyboardInterrupt:
        print("\n\n👋 正在关闭连接...")
    finally:
        # 清理资源
        is_running = False
        try:
            send_finish_session(ws)
            time.sleep(0.5)
            send_finish_connection(ws)
            time.sleep(0.5)
        except:
            pass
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

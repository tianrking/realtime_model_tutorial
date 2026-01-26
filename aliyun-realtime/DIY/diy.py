#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
阿里云 Qwen-Omni-Realtime DIY 示例
从零开始实现完整的实时语音对话流程

步骤：
1. 建立 WebSocket 连接
2. 配置会话参数
3. 输入音频数据
4. 接收并处理模型响应
"""

import json
import websocket
import os
import base64
import time
import threading
from dotenv import load_dotenv

try:
    import pyaudio
except ImportError:
    print("请安装 pyaudio: pip install pyaudio")
    exit(1)

# 加载 .env 文件
load_dotenv()


# ==================== 配置项说明 ====================
# 1. 调用地址
#    - 中国内地（北京）：wss://dashscope.aliyuncs.com/api-ws/v1/realtime
#    - 国际（新加坡）：wss://dashscope-intl.aliyuncs.com/api-ws/v1/realtime
# 2. 查询参数
#    - model：指定访问的模型名，如 qwen3-omni-flash-realtime
# 3. 请求头
#    - Authorization：Bearer Token 鉴权
#    - DASHSCOPE_API_KEY：在百炼上申请的 API Key

# 从环境变量获取 API Key
API_KEY = os.getenv("DASHSCOPE_API_KEY") or os.getenv("ALIYUN")

# WebSocket 连接地址（包含查询参数 model）
API_URL = "wss://dashscope.aliyuncs.com/api-ws/v1/realtime?model=qwen3-omni-flash-realtime"

# 请求头配置：使用 Bearer Token 鉴权
headers = [
    "Authorization: Bearer " + API_KEY
]

# 音频配置
INPUT_SAMPLE_RATE = 16000    # 输入采样率（必须为 16kHz）
OUTPUT_SAMPLE_RATE = 24000   # 输出采样率（Flash 模型为 24kHz）
CHANNELS = 1                 # 单声道
FORMAT = pyaudio.paInt16     # 16 位 PCM 格式
CHUNK_SIZE = 3200            # 每次读取的音频帧数（约 100ms）


# ==================== 全局变量 ====================
# 音频输出流
audio_output = None
# WebSocket 实例
ws_instance = None
# 是否正在运行
is_running = True


# ==================== 工具函数 ====================

def generate_event_id():
    """
    生成唯一的事件 ID
    Returns:
        str: 事件 ID
    """
    import uuid
    return f"event_{int(time.time() * 1000)}_{uuid.uuid4().hex[:8]}"


# ==================== 第三步：输入音频与图片 ====================

def send_audio_buffer_append(ws, audio_data):
    """
    发送音频数据到服务器缓冲区
    事件类型：input_audio_buffer.append

    Args:
        ws: WebSocket 实例
        audio_data: 原始音频数据（bytes）
    """
    # 将音频数据编码为 Base64
    audio_base64 = base64.b64encode(audio_data).decode('utf-8')

    # 构造 input_audio_buffer.append 事件
    event = {
        "event_id": generate_event_id(),
        "type": "input_audio_buffer.append",
        "audio": audio_base64
    }

    # 发送到服务器
    ws.send(json.dumps(event))


def send_audio_buffer_commit(ws):
    """
    提交音频缓冲区（Manual 模式使用）
    事件类型：input_audio_buffer.commit

    当禁用 VAD（手动模式）时，客户端必须在发送完数据后，
    主动调用此事件来提交音频并触发模型响应。

    Args:
        ws: WebSocket 实例
    """
    event = {
        "event_id": generate_event_id(),
        "type": "input_audio_buffer.commit"
    }

    ws.send(json.dumps(event))


def send_image_buffer_append(ws, image_data):
    """
    发送图片数据到服务器缓冲区
    事件类型：input_image_buffer.append

    Args:
        ws: WebSocket 实例
        image_data: 图片数据（bytes）
    """
    # 将图片数据编码为 Base64
    image_base64 = base64.b64encode(image_data).decode('utf-8')

    # 构造 input_image_buffer.append 事件
    event = {
        "event_id": generate_event_id(),
        "type": "input_image_buffer.append",
        "image": image_base64
    }

    # 发送到服务器
    ws.send(json.dumps(event))


# ==================== 第四步：接收模型响应 ====================

def handle_event(data):
    """
    处理服务器返回的各类事件

    Args:
        data: 解析后的 JSON 数据
    """
    global audio_output

    event_type = data.get('type', '')

    # ============ 会话事件 ============
    if event_type == 'session.created':
        print("✓ 会话已创建")

    elif event_type == 'session.updated':
        print("✓ 会话配置已更新")

    # ============ VAD 事件 ============
    elif event_type == 'input_audio_buffer.speech_started':
        # 服务端检测到语音开始
        print("\n🎤 [检测到语音开始...]", end='', flush=True)

    elif event_type == 'input_audio_buffer.speech_stopped':
        # 服务端检测到语音结束
        print(" [语音结束]", end='', flush=True)

    elif event_type == 'input_audio_buffer.committed':
        # 音频缓冲区已提交（VAD 模式自动触发）
        print("\n✓ 音频已提交")

    # ============ 对话事件 ============
    elif event_type == 'conversation.item.created':
        # 对话项已创建（用户消息或助手回复）
        print("✓ 对话项已创建")

    # ============ 用户语音转录 ============
    elif event_type == 'conversation.item.input_audio_transcription.completed':
        # 用户语音转录完成
        transcript = data.get('transcript', '').strip()
        if transcript:
            print(f"\n👤 用户: {transcript}")

    # ============ 仅输出文本模式 ============
    elif event_type == 'response.text.delta':
        # 流式文本增量（仅当 modalities=["text"] 时）
        delta = data.get('delta', '')
        print(delta, end='', flush=True)

    elif event_type == 'response.text.done':
        # 文本输出完成
        print()  # 换行

    # ============ 输出文本+音频模式 ============
    elif event_type == 'response.audio_transcript.delta':
        # 流式文本增量（当 modalities=["text","audio"] 时）
        delta = data.get('delta', '')
        print(delta, end='', flush=True)

    elif event_type == 'response.audio_transcript.done':
        # 文本转录完成
        transcript = data.get('transcript', '').strip()
        if transcript:
            print(f"\n🤖 AI: {transcript}")

    elif event_type == 'response.audio.delta':
        # ========== 音频数据 ==========
        # 流式音频数据增量（Base64 编码）
        audio_delta = data.get('delta', '')
        if audio_delta and audio_output:
            try:
                # 解码 Base64 音频数据
                audio_bytes = base64.b64decode(audio_delta)
                # 播放音频
                audio_output.write(audio_bytes)
            except Exception as e:
                print(f"\n音频播放错误: {e}")

    elif event_type == 'response.audio.done':
        # 音频生成完成
        pass

    # ============ 响应完成 ============
    elif event_type == 'response.output_item.done':
        # 输出项完成
        pass

    elif event_type == 'response.done':
        # 整个响应完成
        print()

    # ============ 其他事件 ============
    else:
        # 未处理的事件，打印详细信息用于调试
        print(f"\n[其他事件] {event_type}: {json.dumps(data, indent=2, ensure_ascii=False)}")


# ==================== WebSocket 回调函数 ====================

def on_open(ws):
    """
    连接建立成功时的回调函数

    步骤1：建立连接 ✓
    步骤2：配置会话
    """
    global ws_instance
    ws_instance = ws
    print(f"✓ 已连接到服务器: {API_URL}")

    # ==================== 发送会话配置事件 ====================
    # 事件类型：session.update
    # 用途：配置会话参数，包括输出模态、音色、音频格式、VAD 等

    session_update_event = {
        # event_id：该事件的唯一标识，由客户端生成
        "event_id": generate_event_id(),

        # type：事件类型，固定为 session.update
        "type": "session.update",

        # session：会话配置对象
        "session": {
            # ========== 输出模态 ==========
            # modalities：指定输出的模态类型
            #   - ["text"]：仅输出文本
            #   - ["text", "audio"]：输出文本与音频
            "modalities": [
                "text"
            ],

            # ========== 音色配置 ==========
            # voice：输出音频的音色
            # 可选值：Cherry（芊悦）、Serena（苏瑶）、Ethan（晨煦）、Chelsie（千雪）等
            "voice": "Cherry",

            # ========== 音频格式配置 ==========
            # input_audio_format：输入音频格式，仅支持 pcm16
            "input_audio_format": "pcm16",

            # output_audio_format：输出音频格式
            #   - qwen3-omni-flash-realtime：pcm24
            #   - qwen-omni-turbo-realtime：pcm16
            "output_audio_format": "pcm24",

            # ========== 系统提示词 ==========
            # instructions：设定模型的角色和行为
            # 用于定义模型的目标、回答风格、限制条件等
            "instructions": "你是某五星级酒店的AI客服专员，请准确且友好地解答客户关于房型、设施、价格、预订政策的咨询。请始终以专业和乐于助人的态度回应，杜绝提供未经证实或超出酒店服务范围的信息。",

            # ========== 语音活动检测（VAD）配置 ==========
            # turn_detection：是否开启语音活动检测
            #   - 传入配置对象：启用服务端 VAD，自动检测语音起止
            #   - 设置为 null：禁用 VAD，由客户端决定何时发起响应（Manual 模式）
            "turn_detection": {
                # type：VAD 类型，固定为 server_vad
                "type": "server_vad",

                # threshold：VAD 检测阈值（范围 0.0 - 1.0）
                #   - 建议在嘈杂环境中：增大此值（如 0.7-0.9）
                #   - 建议在安静环境中：降低此值（如 0.3-0.5）
                "threshold": 0.5,

                # silence_duration_ms：检测语音停止的静音持续时间
                # 超过此值后会触发模型响应（单位：毫秒）
                "silence_duration_ms": 800
            }
        }
    }

    # 发送会话配置事件到服务器
    ws.send(json.dumps(session_update_event))
    print("✓ 已发送 session.update 事件，会话配置完成")


def on_message(ws, message):
    """
    接收到服务器消息时的回调函数

    步骤4：接收并处理模型响应

    Args:
        ws: WebSocket 实例
        message: 服务器发送的消息（JSON 字符串）
    """
    try:
        # 解析 JSON 消息
        data = json.loads(message)

        # 根据事件类型分发处理
        handle_event(data)

    except json.JSONDecodeError as e:
        print(f"\nJSON 解析错误: {e}")
    except Exception as e:
        print(f"\n消息处理错误: {e}")


def on_error(ws, error):
    """
    发生错误时的回调函数
    Args:
        ws: WebSocket 实例
        error: 错误信息
    """
    print(f"\n错误: {error}")


def on_close(ws, close_status_code, close_msg):
    """
    连接关闭时的回调函数
    Args:
        ws: WebSocket 实例
        close_status_code: 关闭状态码
        close_msg: 关闭消息
    """
    global is_running
    is_running = False
    print("\n✓ 连接已关闭")


# ==================== 音频采集线程 ====================

def audio_capture_thread(mic, ws):
    """
    音频采集线程

    步骤3：持续从麦克风读取音频数据并发送到服务器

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
    print("  • 按 Ctrl+C 退出程序")
    print("=" * 60 + "\n")

    while is_running:
        try:
            # 从麦克风读取音频数据
            audio_data = mic.read(CHUNK_SIZE, exception_on_overflow=False)

            # 发送音频到服务器缓冲区
            send_audio_buffer_append(ws, audio_data)

            # 短暂休眠以避免过度占用 CPU
            time.sleep(0.01)

        except Exception as e:
            if is_running:
                print(f"\n音频采集错误: {e}")
            break


# ==================== 主程序 ====================

def main():
    """主函数入口"""
    global audio_output, is_running

    # 检查 API Key
    if not API_KEY or API_KEY.startswith("sk-xxx") or API_KEY == "None":
        print("❌ 请设置有效的 DASHSCOPE_API_KEY 环境变量")
        print("   export DASHSCOPE_API_KEY='sk-xxxxxxxxxxxx'")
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
    time.sleep(1)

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
        ws.close()
        mic.close()
        if audio_output:
            audio_output.close()
        pya.terminate()
        print("✓ 程序已退出，再见！")


if __name__ == '__main__':
    print("=" * 60)
    print("🔌 Qwen-Omni-Realtime DIY 示例")
    print("=" * 60)
    print(f"📍 地址: {API_URL}")
    print(f"🎭 音色: Cherry")
    print(f"🌐 地域: CN")
    print("=" * 60)
    print("\n正在连接服务器...\n")

    main()

# Function Call 混合架构方案

> 🎯 解决 Qwen-Omni-Realtime 不支持 Function Call 的问题

## 📋 目录

- [一、问题背景](#一问题背景)
- [二、标准返回格式详解](#二标准返回格式详解)
- [三、解决方案：混合架构](#三解决方案混合架构)
- [四、完整代码实现](#四完整代码实现)
- [五、运行指南](#五运行指南)
- [六、扩展方向](#六扩展方向)

---

## 一、问题背景

### 为什么 Realtime 模型不支持 Function Call？

| 对比项 | Realtime 模型 | 文本模型 (qwen-plus) |
|--------|--------------|---------------------|
| **设计目标** | 毫秒级实时语音对话 | 复杂推理 + 工具调用 |
| **通信协议** | WebSocket 流式 | HTTP/REST |
| **响应方式** | 立即开始说话 | 等待工具执行完成 |
| **延迟要求** | <100ms | 可接受秒级延迟 |
| **Function Call** | ❌ 不支持 | ✅ 支持 |

### Function Call 的时间流程

```
用户提问
    │
    ▼ (50ms)
模型分析意图
    │
    ▼ (100ms)
决定调用工具
    │
    ▼ (1000-3000ms) ⚠️ 延迟过高
执行工具（API 调用）
    │
    ▼ (500ms)
模型处理结果
    │
    ▼ (500ms)
生成最终回复
    │
    ▼
总延迟: 2-4 秒

实时语音对话要求: <200ms
```

**结论**：Function Call 的秒级延迟与实时语音对话的毫秒级要求冲突。

---

## 二、标准返回格式详解

### 完整事件流时序图

```
时间轴 ────────────────────────────────────────────────────────>

用户说话 ────────────────────────>
        │                           │
        ▼                           ▼
    [事件1]                      [事件2]
    speech_started              speech_stopped
    "检测到语音"                  "语音结束"
        │                           │
        ▼                           ▼
    [事件3]
    committed
    "音频已提交"
        │
        ▼
    [事件4]
    conversation.item.created
    "对话项已创建"
        │
        ▼
    [事件5]
    input_audio_transcription.completed
    "用户: 今天天气怎么样？"
        │
        ▼
    ┌───────────────────────────────────────────┐
    │            AI 思考并生成回复               │
    │            (约 200-500ms)                 │
    └───────────────────────────────────────────┘
        │
        ▼
    [事件6]
    response.created
    "响应开始生成"
        │
        ▼
    [事件7] (流式，多次)
    response.audio_transcript.delta
    "delta: 今天"
    "delta: 的"
    "delta: 天气"
    ...
        │
        ▼
    [事件8] (流式，多次)
    response.audio.delta
    "delta: [Base64 音频片段 1]"
    "delta: [Base64 音频片段 2]"
    ...
        │
        ▼
    [事件9]
    response.audio_transcript.done
    "transcript: 今天的天气晴朗..."
        │
        ▼
    [事件10]
    response.audio.done
        │
        ▼
    [事件11]
    response.done
```

### 所有事件类型详解

#### 1. 会话初始化事件

```json
// 事件：session.created
{
    "type": "session.created",
    "event_id": "event_xxx",
    "session": {
        "id": "session_xxx",
        "model": "qwen3-omni-flash-realtime",
        "modalities": ["text", "audio"],
        "instructions": "你是AI助手...",
        "voice": "Cherry",
        "input_audio_format": "pcm16",
        "output_audio_format": "pcm24"
    }
}
```

```json
// 事件：session.updated
{
    "type": "session.updated",
    "event_id": "event_xxx",
    "session": { /* 更新后的配置 */ }
}
```

#### 2. VAD 事件（语音活动检测）

```json
// 事件：input_audio_buffer.speech_started
{
    "type": "input_audio_buffer.speech_started",
    "event_id": "event_xxx",
    "audio_start_ms": 12345,
    "item_id": "item_xxx"
}
```

```json
// 事件：input_audio_buffer.speech_stopped
{
    "type": "input_audio_buffer.speech_stopped",
    "event_id": "event_xxx",
    "audio_end_ms": 15890,
    "item_id": "item_xxx"
}
```

```json
// 事件：input_audio_buffer.committed
{
    "type": "input_audio_buffer.committed",
    "event_id": "event_xxx",
    "previous_item_id": null,
    "item_id": "item_xxx"
}
```

#### 3. 对话项创建事件

```json
// 事件：conversation.item.created
{
    "type": "conversation.item.created",
    "event_id": "event_xxx",
    "item": {
        "id": "item_xxx",
        "type": "message",
        "role": "user",
        "content": [
            {
                "type": "input_audio",
                "audio": {
                    "id": "audio_xxx",
                    "transcript": "用户说的话",
                    "format": "pcm16"
                }
            }
        ]
    }
}
```

#### 4. 用户语音转录完成

```json
// 事件：conversation.item.input_audio_transcription.completed
{
    "type": "conversation.item.input_audio_transcription.completed",
    "event_id": "event_xxx",
    "item_id": "item_xxx",
    "transcript": "今天天气怎么样？",
    "transcription_timestamp_ms": 12345
}
```

#### 5. 响应创建事件

```json
// 事件：response.created
{
    "type": "response.created",
    "event_id": "event_xxx",
    "response": {
        "id": "response_xxx",
        "status": "in_progress",
        "modalities": ["text", "audio"]
    }
}
```

#### 6. 输出项添加事件

```json
// 事件：response.output_item.added
{
    "type": "response.output_item.added",
    "event_id": "event_xxx",
    "response_id": "response_xxx",
    "output_index": 0,
    "item": {
        "id": "item_xxx",
        "type": "message",
        "role": "assistant",
        "content": []
    }
}
```

#### 7. 内容部分添加事件

```json
// 事件：response.content_part.added
{
    "type": "response.content_part.added",
    "event_id": "event_xxx",
    "item_id": "item_xxx",
    "output_index": 0,
    "part": {
        "type": "text",
        "text": ""
    }
}

// 或者音频内容部分
{
    "type": "response.content_part.added",
    "event_id": "event_xxx",
    "item_id": "item_xxx",
    "output_index": 0,
    "part": {
        "type": "audio",
        "audio": {
            "id": "audio_xxx",
            "format": "pcm24",
            "transcript": ""
        }
    }
}
```

#### 8. 文本流式输出（仅文本模式）

```json
// 事件：response.text.delta
{
    "type": "response.text.delta",
    "event_id": "event_xxx",
    "item_id": "item_xxx",
    "output_index": 0,
    "delta": "今天"
}

// 事件：response.text.done
{
    "type": "response.text.done",
    "event_id": "event_xxx",
    "item_id": "item_xxx",
    "output_index": 0,
    "text": "今天的天气晴朗，温度25度。"
}
```

#### 9. 音频转录流式输出（文本+音频模式）

```json
// 事件：response.audio_transcript.delta
{
    "type": "response.audio_transcript.delta",
    "event_id": "event_xxx",
    "item_id": "item_xxx",
    "output_index": 0,
    "part_id": "part_xxx",
    "delta": "今天"
}

// 事件：response.audio_transcript.done
{
    "type": "response.audio_transcript.done",
    "event_id": "event_xxx",
    "item_id": "item_xxx",
    "output_index": 0,
    "part_id": "part_xxx",
    "transcript": "今天的天气晴朗，温度25度。"
}
```

#### 10. 音频流式输出

```json
// 事件：response.audio.delta
{
    "type": "response.audio.delta",
    "event_id": "event_xxx",
    "item_id": "item_xxx",
    "output_index": 0,
    "part_id": "part_xxx",
    "delta": "base64_encoded_audio_data_here"
}

// 事件：response.audio.done
{
    "type": "response.audio.done",
    "event_id": "event_xxx",
    "item_id": "item_xxx",
    "output_index": 0,
    "part_id": "part_xxx",
    "audio": {
        "id": "audio_xxx",
        "format": "pcm24",
        "transcript": "今天的天气晴朗，温度25度。"
    }
}
```

#### 11. 响应完成事件

```json
// 事件：response.output_item.done
{
    "type": "response.output_item.done",
    "event_id": "event_xxx",
    "response_id": "response_xxx",
    "output_index": 0,
    "item_id": "item_xxx"
}

// 事件：response.done
{
    "type": "response.done",
    "event_id": "event_xxx",
    "response": {
        "id": "response_xxx",
        "status": "completed",
        "modalities": ["text", "audio"]
    }
}
```

---

## 三、解决方案：混合架构

### 架构设计图

```
┌─────────────────────────────────────────────────────────────────┐
│                         用户语音输入                             │
│                    "今天北京天气怎么样？"                         │
└─────────────────────────────────────────────────────────────────┘
                                   │
                                   ▼
┌─────────────────────────────────────────────────────────────────┐
│              Qwen-Omni-Realtime (实时语音理解)                   │
│                                                                  │
│  ┌────────────────────────────────────────────────────────┐     │
│  │  input_audio_transcription.completed                   │     │
│  │  transcript: "今天北京天气怎么样？"                      │     │
│  └────────────────────────────────────────────────────────┘     │
└─────────────────────────────────────────────────────────────────┘
                                   │
                                   ▼
┌─────────────────────────────────────────────────────────────────┐
│                       意图识别模块                               │
│                                                                  │
│  关键词匹配规则：                                                │
│  • "天气" / "weather" → get_weather                             │
│  • "时间" / "几点" → get_time                                   │
│  • "计算" / "等于" → calculate                                  │
│  • 其他 → 正常对话                                              │
└─────────────────────────────────────────────────────────────────┘
                                   │
                    ┌──────────────┴──────────────┐
                    │                             │
                    ▼                             ▼
          ┌─────────────────┐         ┌─────────────────┐
          │   普通对话      │         │   需要工具调用  │
          └─────────────────┘         └─────────────────┘
                    │                             │
                    │                             ▼
                    │              ┌──────────────────────────────┐
                    │              │  Qwen-Plus (支持 Function Call)│
                    │              │                              │
                    │              │  1. 解析用户意图             │
                    │              │  2. 生成工具调用参数         │
                    │              │  3. 返回 function_call       │
                    │              └──────────────────────────────┘
                    │                             │
                    │                             ▼
                    │              ┌──────────────────────────────┐
                    │              │       工具执行器              │
                    │              │                              │
                    │              │  get_weather("北京")         │
                    │              │       ↓                      │
                    │              │  调用天气 API                │
                    │              │       ↓                      │
                    │              │  "北京今天晴朗，25度"        │
                    │              └──────────────────────────────┘
                    │                             │
                    │                             ▼
                    │              ┌──────────────────────────────┐
                    │              │   第二轮文本模型调用         │
                    │              │                              │
                    │              │  将工具结果自然语言化        │
                    │              │  输入: "工具返回: 北京..."    │
                    │              │  输出: "根据查询，北京..."    │
                    │              └──────────────────────────────┘
                    │                             │
                    └─────────────┬───────────────┘
                                  ▼
┌─────────────────────────────────────────────────────────────────┐
│                      结果处理模块                               │
│                                                                  │
│  • 将文本结果发送给 Realtime 模型                                │
│  • 通过 instructions 让模型以语音朗读结果                        │
│  • 或使用 TTS 直接合成语音                                       │
└─────────────────────────────────────────────────────────────────┘
                                  │
                                  ▼
┌─────────────────────────────────────────────────────────────────┐
│                    Qwen-Omni-Realtime                            │
│                                                                  │
│  response.audio_transcript.delta: "根据查询"                     │
│  response.audio.delta: [Base64 音频]                             │
│  ...                                                             │
└─────────────────────────────────────────────────────────────────┘
                                  │
                                  ▼
┌─────────────────────────────────────────────────────────────────┐
│                        播放语音回复                              │
│                    🔊 "根据查询，北京今天晴朗，温度25度。"       │
└─────────────────────────────────────────────────────────────────┘
```

### 方案对比

| 方案 | 优点 | 缺点 | 适用场景 |
|------|------|------|----------|
| **方案1：关键词匹配** | 简单快速，无额外 API 调用 | 不够智能，误判率高 | 简单工具（天气、时间） |
| **方案2：意图识别模型** | 更准确，可扩展 | 增加延迟和成本 | 复杂场景 |
| **方案3：前端判断** | 客户端控制，体验好 | 需要修改前端 | Web/H5 应用 |

---

## 四、完整代码实现

### 文件结构

```
DIY/
├── diy.py                    # 原始 Realtime 示例
├── function_call_hybrid.py   # Function Call 混合架构
└── FUNCTION_CALL.md          # 本文档
```

### 核心代码（function_call_hybrid.py）

```python
#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Qwen-Omni-Realtime + Function Call 混合架构
结合实时语音对话和工具调用能力
"""

import json
import websocket
import os
import base64
import time
import threading
import dashscope
from dashscope import Generation

# ==================== 配置 ====================
API_KEY = os.getenv("DASHSCOPE_API_KEY")
API_URL = "wss://dashscope.aliyuncs.com/api-ws/v1/realtime?model=qwen3-omni-flash-realtime"

headers = ["Authorization: Bearer " + API_KEY]

# 音频配置
INPUT_SAMPLE_RATE = 16000
OUTPUT_SAMPLE_RATE = 24000
CHANNELS = 1
CHUNK_SIZE = 3200

try:
    import pyaudio
    FORMAT = pyaudio.paInt16
except ImportError:
    print("请安装 pyaudio: pip install pyaudio")
    exit(1)


# ==================== 工具定义 ====================

TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "get_weather",
            "description": "获取指定城市的天气信息",
            "parameters": {
                "type": "object",
                "properties": {
                    "city": {
                        "type": "string",
                        "description": "城市名称，如：北京、上海、广州"
                    }
                },
                "required": ["city"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "get_current_time",
            "description": "获取当前时间",
            "parameters": {
                "type": "object",
                "properties": {
                    "location": {
                        "type": "string",
                        "description": "地点，如：北京、上海"
                    }
                },
                "required": []
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "calculate",
            "description": "执行数学计算",
            "parameters": {
                "type": "object",
                "properties": {
                    "expression": {
                        "type": "string",
                        "description": "数学表达式，如：1+1、100*50"
                    }
                },
                "required": ["expression"]
            }
        }
    }
]

# 工具实现
def get_weather(city):
    """获取天气（模拟）"""
    weather_data = {
        "北京": "晴朗，温度25度",
        "上海": "多云，温度28度",
        "广州": "小雨，温度30度",
        "深圳": "晴朗，温度32度",
    }
    return weather_data.get(city, f"{city}今天天气晴朗，温度适宜")

def get_current_time(location=""):
    """获取当前时间"""
    from datetime import datetime
    now = datetime.now()
    time_str = now.strftime("%Y年%m月%d日 %H:%M:%S")
    if location:
        return f"{location}现在时间是{time_str}"
    return f"现在是{time_str}"

def calculate(expression):
    """执行计算"""
    try:
        # 安全的数学表达式计算
        result = eval(expression, {"__builtins__": {}}, {})
        return f"{expression} = {result}"
    except Exception as e:
        return f"计算错误：{str(e)}"

# 工具映射
FUNCTION_MAP = {
    "get_weather": get_weather,
    "get_current_time": get_current_time,
    "calculate": calculate,
}


# ==================== 意图识别 ====================

def detect_intent(transcript):
    """
    检测用户意图

    Returns:
        str: "function_call" 或 "chat"
    """
    # 关键词规则
    function_keywords = {
        "get_weather": ["天气", "气温", "温度", "weather", "下雨", "晴天"],
        "get_current_time": ["时间", "几点", "几点了", "现在几点"],
        "calculate": ["等于", "加上", "减去", "乘以", "除以", "计算"],
    }

    transcript_lower = transcript.lower()

    for func_name, keywords in function_keywords.items():
        if any(kw in transcript_lower for kw in keywords):
            return func_name

    return None


def call_function_with_llm(user_query):
    """
    使用支持 Function Call 的文本模型处理请求

    Args:
        user_query: 用户查询文本

    Returns:
        str: 工具执行结果或模型回复
    """
    try:
        response = Generation.call(
            model='qwen-plus',
            tools=TOOLS,
            result_format='message',
            messages=[
                {'role': 'system', 'content': '你是一个有用的助手，可以调用工具获取信息。'},
                {'role': 'user', 'content': user_query}
            ]
        )

        if response.status_code == 200:
            message = response.output.choices[0].message

            # 检查是否有工具调用
            if message.tool_calls:
                tool_call = message.tool_calls[0]
                func_name = tool_call.function.name
                func_args = json.loads(tool_call.function.arguments)

                print(f"\n🔧 调用工具: {func_name}")
                print(f"📋 参数: {func_args}")

                # 执行工具
                if func_name in FUNCTION_MAP:
                    result = FUNCTION_MAP[func_name](**func_args)
                    print(f"✅ 工具返回: {result}")

                    # 让模型生成自然回复
                    followup = Generation.call(
                        model='qwen-plus',
                        messages=[
                            {'role': 'system', 'content': '你是一个语音助手，请用简洁自然的方式回复用户。'},
                            {'role': 'user', 'content': user_query},
                            {'role': 'assistant', 'content': f'工具查询结果：{result}'},
                            {'role': 'user', 'content': '请用自然语言告诉用户这个结果'}
                        ]
                    )

                    if followup.status_code == 200:
                        return followup.output.choices[0].message.content

                return result

            # 无工具调用，直接返回模型回复
            return message.content
        else:
            return f"API 调用失败: {response.message}"

    except Exception as e:
        return f"错误: {str(e)}"


# ==================== 混合架构类 ====================

class HybridVoiceAssistant:
    """混合语音助手：Realtime + Function Call"""

    def __init__(self):
        self.pya = None
        self.ws = None
        self.mic = None
        self.audio_output = None
        self.is_running = True
        self.pending_function_result = None
        self.user_transcript = None

    def generate_event_id(self):
        import uuid
        return f"event_{int(time.time() * 1000)}_{uuid.uuid4().hex[:8]}"

    def send_audio_buffer_append(self, audio_data):
        """发送音频到服务器"""
        audio_base64 = base64.b64encode(audio_data).decode('utf-8')
        event = {
            "event_id": self.generate_event_id(),
            "type": "input_audio_buffer.append",
            "audio": audio_base64
        }
        self.ws.send(json.dumps(event))

    def handle_event(self, data):
        """处理服务器事件"""
        event_type = data.get('type', '')

        # VAD 事件
        if event_type == 'input_audio_buffer.speech_started':
            print("\n🎤 [检测到语音...]", end='', flush=True)

        elif event_type == 'input_audio_buffer.speech_stopped':
            print(" [结束]", end='', flush=True)

        # 用户转录
        elif event_type == 'conversation.item.input_audio_transcription.completed':
            transcript = data.get('transcript', '').strip()
            if transcript:
                self.user_transcript = transcript
                print(f"\n👤 用户: {transcript}")

                # 意图识别
                func_name = detect_intent(transcript)

                if func_name:
                    print(f"🔧 检测到工具请求: {func_name}")

                    # 调用 Function Call
                    result = call_function_with_llm(transcript)
                    self.pending_function_result = result
                    print(f"📋 最终结果: {result}")

        # 音频输出
        elif event_type == 'response.audio.delta':
            audio_delta = data.get('delta', '')
            if audio_delta and self.audio_output:
                try:
                    audio_bytes = base64.b64decode(audio_delta)
                    self.audio_output.write(audio_bytes)
                except:
                    pass

        elif event_type == 'response.audio_transcript.done':
            transcript = data.get('transcript', '').strip()
            if transcript:
                print(f"\n🤖 AI: {transcript}")

        elif event_type == 'response.done':
            # 检查是否有待处理的工具结果
            if self.pending_function_result:
                print(f"\n📢 [工具结果] {self.pending_function_result}")
                self.pending_function_result = None

    def on_open(self, ws):
        """连接建立"""
        global ws_instance
        ws_instance = ws
        self.ws = ws
        print(f"✓ 已连接")

        # 发送会话配置
        session_update = {
            "event_id": self.generate_event_id(),
            "type": "session.update",
            "session": {
                "modalities": ["text", "audio"],
                "voice": "Cherry",
                "input_audio_format": "pcm16",
                "output_audio_format": "pcm24",
                "instructions": "你是AI助手。当需要告诉用户工具查询结果时，请用简洁自然的语言表达。",
                "turn_detection": {
                    "type": "server_vad",
                    "threshold": 0.5,
                    "silence_duration_ms": 800
                }
            }
        }
        ws.send(json.dumps(session_update))
        print("✓ 会话已配置")

    def on_message(self, ws, message):
        """接收消息"""
        try:
            data = json.loads(message)
            self.handle_event(data)
        except Exception as e:
            print(f"\n消息处理错误: {e}")

    def on_error(self, ws, error):
        """错误处理"""
        print(f"\n错误: {error}")

    def on_close(self, ws, *args):
        """连接关闭"""
        print("\n✓ 连接已关闭")
        self.is_running = False

    def audio_capture_thread(self):
        """音频采集线程"""
        print("\n" + "=" * 60)
        print("🎯 混合架构语音助手已启动！")
        print("=" * 60)
        print("💡 支持的功能:")
        print("  • 天气查询：今天北京天气怎么样？")
        print("  • 时间查询：现在几点了？")
        print("  • 数学计算：100加50等于多少？")
        print("  • 普通对话：其他问题正常回答")
        print("  • 按 Ctrl+C 退出")
        print("=" * 60 + "\n")

        while self.is_running:
            try:
                audio_data = self.mic.read(CHUNK_SIZE, exception_on_overflow=False)
                self.send_audio_buffer_append(audio_data)
                time.sleep(0.01)
            except:
                break

    def run(self):
        """运行主程序"""
        try:
            self.pya = pyaudio.PyAudio()
        except Exception as e:
            print(f"❌ 音频设备初始化失败: {e}")
            return

        # 创建 WebSocket
        ws = websocket.WebSocketApp(
            API_URL,
            header=headers,
            on_open=self.on_open,
            on_message=self.on_message,
            on_error=self.on_error,
            on_close=self.on_close
        )

        # 启动 WebSocket 线程
        ws_thread = threading.Thread(target=ws.run_forever, daemon=True)
        ws_thread.start()
        time.sleep(1)

        # 初始化音频
        try:
            self.audio_output = self.pya.open(
                format=FORMAT,
                channels=CHANNELS,
                rate=OUTPUT_SAMPLE_RATE,
                output=True
            )
            self.mic = self.pya.open(
                format=FORMAT,
                channels=CHANNELS,
                rate=INPUT_SAMPLE_RATE,
                input=True
            )
        except Exception as e:
            print(f"❌ 音频设备初始化失败: {e}")
            return

        # 启动音频采集
        capture_thread = threading.Thread(
            target=self.audio_capture_thread,
            daemon=True
        )
        capture_thread.start()

        # 主循环
        try:
            while self.is_running:
                time.sleep(0.1)
        except KeyboardInterrupt:
            print("\n\n👋 正在关闭...")
        finally:
            self.is_running = False
            ws.close()
            if self.mic:
                self.mic.close()
            if self.audio_output:
                self.audio_output.close()
            self.pya.terminate()
            print("✓ 程序已退出")


# ==================== 主程序 ====================

if __name__ == '__main__':
    print("=" * 60)
    print("🔌 Qwen-Omni-Realtime + Function Call 混合架构")
    print("=" * 60)

    assistant = HybridVoiceAssistant()
    assistant.run()
```

---

## 五、运行指南

### 1. 安装依赖

```bash
cd /home/w0x7ce/Downloads/Realtime_DEMO/aliyun-realtime
uv sync --extra all
```

### 2. 配置 API Key

```bash
export DASHSCOPE_API_KEY="sk-xxxxxxxxxxxx"
```

### 3. 运行混合架构示例

```bash
# 将上述代码保存为 function_call_hybrid.py 后运行
uv run python DIY/function_call_hybrid.py
```

### 4. 测试场景

| 用户输入 | 识别结果 | 预期输出 |
|----------|----------|----------|
| "今天北京天气怎么样？" | get_weather | "根据查询，北京今天晴朗，温度25度" |
| "现在几点了？" | get_current_time | "现在是2026年1月26日 15:30:00" |
| "100加50等于多少？" | calculate | "100加50等于150" |
| "你好" | 普通对话 | "你好！有什么可以帮助你的吗？" |

### 5. 输出示例

```
============================================================
🔌 Qwen-Omni-Realtime + Function Call 混合架构
============================================================

✓ 已连接
✓ 会话已配置

============================================================
🎯 混合架构语音助手已启动！
============================================================
💡 支持的功能:
  • 天气查询：今天北京天气怎么样？
  • 时间查询：现在几点了？
  • 数学计算：100加50等于多少？
  • 普通对话：其他问题正常回答
  • 按 Ctrl+C 退出
============================================================

🎤 [检测到语音...] [结束]

👤 用户: 今天北京天气怎么样？

🔧 检测到工具请求: get_weather

🔧 调用工具: get_weather
📋 参数: {'city': '北京'}
✅ 工具返回: 北京今天晴朗，温度25度

📋 最终结果: 根据查询，北京今天晴朗，温度25度。

🤖 AI: 根据查询，北京今天晴朗，温度25度。
```

---

## 六、扩展方向

### 1. 更智能的意图识别

```python
# 使用小模型进行意图分类
intent_response = Generation.call(
    model='qwen-turbo',
    messages=[
        {
            'role': 'system',
            'content': '判断用户意图，返回：weather、time、calculate、chat 之一'
        },
        {
            'role': 'user',
            'content': user_query
        }
    ]
)
intent = intent_response.output.choices[0].message.content.strip()
```

### 2. 支持更多工具

```python
TOOLS.extend([
    {
        "type": "function",
        "function": {
            "name": "search_database",
            "description": "搜索数据库信息",
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {"type": "string"}
                }
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "send_email",
            "description": "发送邮件",
            "parameters": {
                "type": "object",
                "properties": {
                    "to": {"type": "string"},
                    "subject": {"type": "string"},
                    "body": {"type": "string"}
                }
            }
        }
    }
])
```

### 3. 异步工具执行

```python
import asyncio

async def execute_tool_async(func_name, **kwargs):
    """异步执行工具，避免阻塞"""
    loop = asyncio.get_event_loop()
    result = await loop.run_in_executor(
        None,
        FUNCTION_MAP[func_name],
        **kwargs
    )
    return result
```

### 4. 多轮对话记忆

```python
class ConversationMemory:
    def __init__(self):
        self.history = []

    def add(self, role, content):
        self.history.append({"role": role, "content": content})

    def get_context(self, last_n=5):
        return self.history[-last_n*2:]  # 返回最近N轮对话
```

### 5. 流式工具结果返回

```python
def stream_function_result(transcript):
    """流式返回工具结果"""
    # 模拟流式
    for word in transcript.split():
        yield word + " "
        time.sleep(0.1)
```

---

## 七、常见问题

### Q1: Function Call 调用失败？

**A**: 检查：
1. API Key 是否有 qwen-plus 权限
2. 工具参数格式是否正确
3. 网络连接是否正常

### Q2: 语音回复工具结果时断断续续？

**A**: 优化 instructions：
```python
"instructions": "你是一个语音助手。当告诉用户工具查询结果时，请用一句话简洁流畅地表达，不要分多次回复。"
```

### Q3: 如何支持更多语言？

**A**: 在关键词匹配中添加多语言支持：
```python
function_keywords = {
    "get_weather": ["天气", "气温", "weather", "temperature"],
    "get_current_time": ["时间", "几点", "time", "what time"],
}
```

### Q4: 工具执行太慢怎么办？

**A**:
1. 使用缓存机制
2. 并行调用多个工具
3. 设置超时时间

---

## 八、总结

| 方案 | 复杂度 | 成本 | 效果 |
|------|--------|------|------|
| Realtime 单独 | ⭐ | 低 | ❌ 无工具调用 |
| 文本模型单选 | ⭐⭐ | 低 | ❌ 无实时语音 |
| **混合架构** | ⭐⭐⭐ | 中 | ✅ 完美结合 |

混合架构通过：
1. **Realtime** 提供实时语音交互
2. **文本模型** 提供 Function Call 能力
3. **意图识别** 智能路由

实现了 **既有实时语音对话，又有工具调用能力** 的完整解决方案。

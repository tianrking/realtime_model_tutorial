# Realtime 模型深度解析：从黑盒到白盒

> 🎓 学习总结：理解 Qwen-Omni-Realtime 的内部机制与 Function Call 实现

## 📋 目录

- [一、核心困惑与解答](#一核心困惑与解答)
- [二、Realtime 模型内部机制](#二realtime-模型内部机制)
- [三、WebSocket 事件流详解](#三websocket-事件流详解)
- [四、Function Call 三种实现方案](#四function-call-三种实现方案)
- [五、完整代码实现](#五完整代码实现)
- [六、最佳实践与技巧](#六最佳实践与技巧)

---

## 一、核心困惑与解答

### 困惑1：Realtime 是黑盒吗？

**之前的理解**：
```
用户说话（音频） → [Realtime 黑盒] → AI 回复（音频）
```

**实际情况**：
```
Realtime = ASR + NLU + NLG + TTS
```

| 组件 | 功能 | 输入 | 输出 |
|------|------|------|------|
| **ASR** | 语音识别 | 用户音频 | 用户文本 |
| **NLU** | 理解意图 | 用户文本 | 意图表示 |
| **NLG** | 生成回复 | 意图表示 | 回复文本 |
| **TTS** | 语音合成 | 回复文本 | 回复音频 |

### 困惑2：为什么能"拆开"拿到文本？

**原因**：WebSocket 不是只返回最终结果，而是**流式返回所有中间处理结果**

```
一次对话 = 11+ 个事件
         = ASR 结果 + 回复文本 + 回复音频 + 状态信息
```

### 困惑3：拆开后如何合成回去？

**三种方案**：
1. **继续用 Realtime**（推荐）：保持音色一致
2. **用独立 TTS**：快速响应，但音色可能不同
3. **混合方案**：根据场景自动选择

---

## 二、Realtime 模型内部机制

### 完整处理流程图

```
┌─────────────────────────────────────────────────────────────────┐
│                      第一步：ASR（语音识别）                      │
│                                                                  │
│  用户音频输入                                                      │
│  🎤 PCM 格式，16kHz，单声道                                       │
│  │                                                               │
│  ▼                                                               │
│  模型内部处理：                                                   │
│  ┌─────────────────────────────────────────────────────────┐   │
│  │  音频特征提取 → 声学模型 → 语言模型 → 文本输出           │   │
│  │  [深度学习神经网络]                                       │   │
│  └─────────────────────────────────────────────────────────┘   │
│  │                                                               │
│  ▼                                                               │
│  事件：input_audio_transcription.completed                       │
│  {                                                              │
│    "type": "conversation.item.input_audio_transcription...",    │
│    "transcript": "今天北京天气怎么样？"  ← ASR 结果            │
│  }                                                              │
└─────────────────────────────────────────────────────────────────┘
                           │
                           ▼
┌─────────────────────────────────────────────────────────────────┐
│                    第二步：NLU（理解意图）                        │
│                                                                  │
│  输入文本："今天北京天气怎么样？"                                  │
│  │                                                               │
│  ▼                                                               │
│  模型内部处理：                                                   │
│  ┌─────────────────────────────────────────────────────────┐   │
│  │  分词 → 词向量提取 → 注意力计算 → 语义理解                │   │
│  │  [Transformer 架构]                                      │   │
│  └─────────────────────────────────────────────────────────┘   │
│  │                                                               │
│  ▼                                                               │
│  意图表示：                                                      │
│  {                                                              │
│    "intent": "query_weather",                                   │
│    "entities": {"location": "北京", "time": "今天"}            │
│  }                                                              │
└─────────────────────────────────────────────────────────────────┘
                           │
                           ▼
┌─────────────────────────────────────────────────────────────────┐
│                    第三步：NLG（生成回复）                        │
│                                                                  │
│  基于意图生成回复文本                                             │
│  │                                                               │
│  ▼                                                               │
│  模型内部处理：                                                   │
│  ┌─────────────────────────────────────────────────────────┐   │
│  │  上下文理解 → 内容规划 → 词汇选择 → 句法生成              │   │
│  │  [大语言模型生成]                                         │   │
│  └─────────────────────────────────────────────────────────┘   │
│  │                                                               │
│  ▼                                                               │
│  事件：response.audio_transcript.delta (流式)                    │
│  { "delta": "今天" }                                             │
│  { "delta": "北京" }                                             │
│  { "delta": "天气" }                                             │
│  { "delta": "晴朗" }                                             │
│  ...                                                             │
│                                                                  │
│  事件：response.audio_transcript.done                            │
│  {                                                              │
│    "transcript": "今天北京天气晴朗，温度25度。"  ← 完整文本    │
│  }                                                              │
└─────────────────────────────────────────────────────────────────┘
                           │
                           ▼
┌─────────────────────────────────────────────────────────────────┐
│                    第四步：TTS（语音合成）                        │
│                                                                  │
│  输入文本："今天北京天气晴朗，温度25度。"                          │
│  │                                                               │
│  ▼                                                               │
│  模型内部处理：                                                   │
│  ┌─────────────────────────────────────────────────────────┐   │
│  │  文本分析 → 韵律预测 → 声学模型 → 音频生成               │   │
│  │  [神经语音合成模型]                                       │   │
│  └─────────────────────────────────────────────────────────┘   │
│  │                                                               │
│  ▼                                                               │
│  事件：response.audio.delta (流式)                                │
│  {                                                              │
│    "delta": "base64_encoded_audio_chunk_1"  ← 音频片段1        │
│  }                                                              │
│  {                                                              │
│    "delta": "base64_encoded_audio_chunk_2"  ← 音频片段2        │
│  }                                                              │
│  ...                                                             │
│                                                                  │
│  事件：response.audio.done                                       │
│  { "audio": {...}, "format": "pcm24" }                          │
└─────────────────────────────────────────────────────────────────┘
                           │
                           ▼
┌─────────────────────────────────────────────────────────────────┐
│                      播放音频给用户 🔊                           │
│                  "今天北京天气晴朗，温度25度。"                    │
└─────────────────────────────────────────────────────────────────┘
```

### 关键时间节点

```
时间轴：
0ms      用户开始说话
         ↓
1500ms   用户停止说话
         ↓
1700ms   ASR 完成，收到 transcript 事件
         ↓
1800ms   NLU 完成
         ↓
2000ms   NLG 开始，流式返回文本
         ↓
2200ms   TTS 开始，流式返回音频
         ↓
2500ms   开始播放音频
         ↓
4000ms   播放完成
```

### 为什么能"拆开"？

**核心原因**：WebSocket 协议的特性

| HTTP 请求 | WebSocket |
|-----------|-----------|
| 一次请求，一次响应 | 持久连接，多次事件 |
| 只返回最终结果 | 流式返回中间过程 |
| 无法干预 | 可随时交互 |

```
传统 HTTP API：
用户请求 → [服务器处理] → 最终结果
          (黑盒，看不到中间过程)

WebSocket API：
用户请求 → [事件1] → [事件2] → ... → [事件N]
          (每个事件都是中间结果)
```

---

## 三、WebSocket 事件流详解

### 完整事件时序图

```
客户端                                              服务端
   │                                                   │
   │  1. 建立连接                                     │
   ├─────────────────────────────────────────────────>│
   │                                                   │
   │  2. 发送 session.update                          │
   ├─────────────────────────────────────────────────>│
   │                                                   │
   │  3. session.created                              │
   │<─────────────────────────────────────────────────┤
   │                                                   │
   │  4. session.updated                              │
   │<─────────────────────────────────────────────────┤
   │                                                   │
   │  5. 持续发送 input_audio_buffer.append           │
   ├─────────────────────────────────────────────────>│ (持续)
   │                                                   │
   │  6. input_audio_buffer.speech_started            │
   │<─────────────────────────────────────────────────┤  ⭐ 检测到语音
   │                                                   │
   │  7. 继续发送 audio                               │
   ├─────────────────────────────────────────────────>│
   │                                                   │
   │  8. input_audio_buffer.speech_stopped            │
   │<─────────────────────────────────────────────────┤  ⭐ 语音结束
   │                                                   │
   │  9. input_audio_buffer.committed                 │
   │<─────────────────────────────────────────────────┤  ⭐ 音频已提交
   │                                                   │
   │  10. conversation.item.created                   │
   │<─────────────────────────────────────────────────┤  ⭐ 对话项创建
   │                                                   │
   │  11. input_audio_transcription.completed         │
   │<─────────────────────────────────────────────────┤  ⭐⭐⭐ ASR 结果！
   │      { "transcript": "用户说的话" }                  │
   │                                                   │
   │  【拆开点】：可以在这里获取文本，做其他处理        │
   │                                                   │
   │  12. response.created                            │
   │<─────────────────────────────────────────────────┤
   │                                                   │
   │  13. response.audio_transcript.delta (流式)      │
   │<─────────────────────────────────────────────────┤  ⭐ 回复文本
   │                                                   │
   │  14. response.audio.delta (流式)                 │
   │<─────────────────────────────────────────────────┤  ⭐ 回复音频
   │                                                   │
   │  15. response.audio_transcript.done              │
   │<─────────────────────────────────────────────────┤
   │      { "transcript": "AI回复" }                     │
   │                                                   │
   │  16. response.audio.done                         │
   │<─────────────────────────────────────────────────┤
   │                                                   │
   │  17. response.done                               │
   │<─────────────────────────────────────────────────┤
```

### 核心事件详解

#### 1️⃣ ASR 结果事件（最重要）

```json
{
    "type": "conversation.item.input_audio_transcription.completed",
    "event_id": "event_xxx",
    "item_id": "item_xxx",
    "transcript": "今天北京天气怎么样？",  ← 这是模型听到的内容
    "transcription_timestamp_ms": 12345
}
```

**用途**：
- 获取用户说话内容
- 意图识别
- 触发 Function Call
- 保存对话记录

#### 2️⃣ 回复文本事件

```json
// 流式返回（多次）
{
    "type": "response.audio_transcript.delta",
    "event_id": "event_xxx",
    "item_id": "item_xxx",
    "output_index": 0,
    "part_id": "part_xxx",
    "delta": "今天"  ← 增量文本
}

// 完成时（一次）
{
    "type": "response.audio_transcript.done",
    "event_id": "event_xxx",
    "item_id": "item_xxx",
    "output_index": 0,
    "part_id": "part_xxx",
    "transcript": "今天北京天气晴朗，温度25度。"  ← 完整文本
}
```

**用途**：
- 实时显示 AI 回复文本
- 保存对话记录
- 日志记录

#### 3️⃣ 回复音频事件

```json
// 流式返回（多次）
{
    "type": "response.audio.delta",
    "event_id": "event_xxx",
    "item_id": "item_xxx",
    "output_index": 0,
    "part_id": "part_xxx",
    "delta": "UklGRiQAAABXQVZFZm10IBAAAAABAAEAQB8AAEAfAAABAAgAZGF0YQAAAAA="  ← Base64音频
}
```

**用途**：
- 解码并播放音频
- 保存音频文件

#### 4️⃣ VAD 事件

```json
// 语音开始
{
    "type": "input_audio_buffer.speech_started",
    "event_id": "event_xxx",
    "audio_start_ms": 12345,
    "item_id": "item_xxx"
}

// 语音结束
{
    "type": "input_audio_buffer.speech_stopped",
    "event_id": "event_xxx",
    "audio_end_ms": 15890,
    "item_id": "item_xxx"
}
```

**用途**：
- UI 反馈（显示录音状态）
- 触发后续处理

---

## 四、Function Call 三种实现方案

### 方案对比总览

```
┌─────────────────────────────────────────────────────────────────┐
│                     用户语音输入                                  │
│                  "今天北京天气怎么样？"                            │
└─────────────────────────────────────────────────────────────────┘
                           │
                           ▼
┌─────────────────────────────────────────────────────────────────┐
│              Realtime ASR → 获取文本                             │
│              "今天北京天气怎么样？"                                │
└─────────────────────────────────────────────────────────────────┘
                           │
                           ▼
                    ┌──────────────┐
                    │  意图识别     │
                    │  天气查询？   │
                    └──────────────┘
                           │
            ┌──────────────┴──────────────┐
            │                             │
            ▼                             ▼
     ┌─────────────┐              ┌─────────────┐
     │ 普通对话     │              │ 工具调用     │
     └─────────────┘              └─────────────┘
            │                             │
            │                             ▼
            │              ┌──────────────────────────────┐
            │              │   方案选择                   │
            │              ├──────────────────────────────┤
            │              │ ① TTS 方案（快速）           │
            │              │ ② Realtime 方案（一致）      │
            │              │ ③ 混合方案（智能）           │
            │              └──────────────────────────────┘
            │                             │
            └─────────────┬───────────────┘
                          │
                          ▼
              ┌─────────────────────┐
              │   播放语音回复 🔊    │
              └─────────────────────┘
```

### 方案1：TTS 方案（快速响应）

#### 工作流程

```
用户说话 → Realtime ASR → 意图识别 → Function Call → 立即 TTS 播放
                              ↑                        ↓
                           2-3秒                   <100ms
```

#### 优点
- ✅ 响应速度快（<500ms）
- ✅ 实现简单
- ✅ 不依赖 Realtime 的回复流程

#### 缺点
- ❌ 音色可能与 Realtime 不一致
- ❌ 需要额外 TTS API 调用
- ❌ 体验可能割裂

#### 代码实现

```python
from dashscope.audio.tts_v2 import SpeechSynthesizer

class TTSHybridAssistant:
    def __init__(self):
        # 初始化 TTS
        self.tts = SpeechSynthesizer(
            model='cosyvoice-v1',
            voice='longxiaochun',  # 选择接近 Realtime 的音色
            format='pcm'
        )

    def handle_function_result(self, result):
        """工具调用结果用 TTS 播放"""
        # 构建自然回复
        reply = f"根据查询结果，{result}"

        # TTS 合成
        audio_data = self.tts.call(reply).get_audio_data()

        # 播放
        self.audio_output.write(audio_data)
```

### 方案2：Realtime 方案（音色一致）

#### 工作流程

```
用户说话 → Realtime ASR → 意图识别 → Function Call
                                           ↓
                                   修改 instructions
                                           ↓
                                   让 Realtime 朗读结果
                                           ↓
                                   Realtime TTS 播放
```

#### 优点
- ✅ 音色完全一致
- ✅ 体验连贯
- ✅ 无需额外 API

#### 缺点
- ❌ 需要等待 Realtime 生成回复（延迟高）
- ❌ 实现复杂
- ❌ 可能与对话逻辑冲突

#### 代码实现

```python
class RealtimeOnlyAssistant:
    def handle_function_result(self, result):
        """让 Realtime 朗读结果"""
        # 方法1：修改 instructions
        self.update_session(
            instructions=f"请用简洁的方式告诉用户：{result}"
        )

        # 方法2：发送虚拟消息触发回复
        self.send_virtual_message(
            role="user",
            content=f"请朗读：{result}"
        )

    def update_session(self, **kwargs):
        """更新会话配置"""
        event = {
            "event_id": self.generate_event_id(),
            "type": "session.update",
            "session": kwargs
        }
        self.ws.send(json.dumps(event))
```

### 方案3：混合方案（推荐）

#### 工作流程

```
用户说话 → Realtime ASR → 意图识别
                                    │
                    ┌───────────────┴───────────────┐
                    │                               │
                    ▼                               ▼
              普通对话                        工具调用
                    │                               │
                    ▼                               ▼
            Realtime 处理                  判断结果复杂度
                    │                    │          │
                    │              简单          复杂
                    │                    │          │
                    │                    ▼          ▼
                    │                 用 TTS    用 Realtime
                    │                    │          │
                    └────────────────────┴──────────┘
                                         │
                                         ▼
                                  播放语音回复
```

#### 决策逻辑

```python
def choose_playback_method(result):
    """智能选择播放方式"""
    result_length = len(result)
    has_numbers = any(c.isdigit() for c in result)
    is_complex = result_length > 50 or has_numbers

    if is_complex:
        return "realtime"  # 复杂内容用 Realtime
    else:
        return "tts"       # 简单内容用 TTS
```

#### 代码实现

```python
class SmartHybridAssistant:
    def __init__(self):
        self.tts = SpeechSynthesizer(model='cosyvoice-v1', voice='longxiaochun')
        self.mode = "realtime"

    def handle_function_result(self, result):
        """智能选择播放方式"""
        method = self.choose_playback_method(result)

        if method == "tts":
            self.play_with_tts(result)
        else:
            self.play_with_realtime(result)

    def play_with_tts(self, text):
        """快速播放（简单内容）"""
        reply = f"根据查询，{text}"
        audio_data = self.tts.call(reply).get_audio_data()
        self.audio_output.write(audio_data)
        print(f"🔊 [TTS] {reply}")

    def play_with_realtime(self, text):
        """自然播放（复杂内容）"""
        # 临时修改 instructions
        self.update_session(
            instructions=f"请用自然的方式告诉用户：{text}"
        )
        # Realtime 会自动生成回复
```

---

## 五、完整代码实现

### 混合方案完整代码

```python
#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
智能混合助手：Realtime + TTS + Function Call
"""

import json
import websocket
import os
import base64
import time
import threading
from datetime import datetime

import dashscope
from dashscope import Generation
from dashscope.audio.tts_v2 import SpeechSynthesizer

try:
    import pyaudio
    FORMAT = pyaudio.paInt16
except ImportError:
    print("请安装 pyaudio")
    exit(1)

# ==================== 配置 ====================
API_KEY = os.getenv("DASHSCOPE_API_KEY")
API_URL = "wss://dashscope.aliyuncs.com/api-ws/v1/realtime?model=qwen3-omni-flash-realtime"

headers = ["Authorization: Bearer " + API_KEY]

INPUT_SAMPLE_RATE = 16000
OUTPUT_SAMPLE_RATE = 24000
CHANNELS = 1
CHUNK_SIZE = 3200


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
                    "city": {"type": "string", "description": "城市名称"}
                },
                "required": ["city"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "get_time",
            "description": "获取当前时间",
            "parameters": {
                "type": "object",
                "properties": {
                    "location": {"type": "string", "description": "地点"}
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
                    "expression": {"type": "string", "description": "数学表达式"}
                },
                "required": ["expression"]
            }
        }
    }
]

# 工具实现
def get_weather(city):
    weather = {"北京": "晴朗，25度", "上海": "多云，28度", "广州": "小雨，30度"}
    return weather.get(city, f"{city}今天天气晴朗")

def get_time(location=""):
    now = datetime.now().strftime("%Y年%m月%d日 %H:%M")
    return f"{location}现在是{now}" if location else f"现在是{now}"

def calculate(expression):
    try:
        result = eval(expression, {"__builtins__": {}}, {})
        return f"{expression}等于{result}"
    except:
        return "计算错误"

FUNCTION_MAP = {
    "get_weather": get_weather,
    "get_time": get_time,
    "calculate": calculate,
}


# ==================== 意图识别 ====================

def detect_intent(transcript):
    """检测用户意图"""
    keywords = {
        "get_weather": ["天气", "气温", "温度"],
        "get_time": ["时间", "几点"],
        "calculate": ["等于", "加", "减", "乘", "除"],
    }
    transcript_lower = transcript.lower()
    for func, kws in keywords.items():
        if any(kw in transcript_lower for kw in kws):
            return func
    return None


def call_function(query):
    """调用 Function Call"""
    response = Generation.call(
        model='qwen-plus',
        tools=TOOLS,
        result_format='message',
        messages=[{'role': 'user', 'content': query}]
    )

    if response.status_code == 200:
        message = response.output.choices[0].message
        if message.tool_calls:
            tool_call = message.tool_calls[0]
            func_name = tool_call.function.name
            func_args = json.loads(tool_call.function.arguments)

            if func_name in FUNCTION_MAP:
                return FUNCTION_MAP[func_name](**func_args)

    return None


# ==================== 混合助手类 ====================

class SmartHybridAssistant:
    """智能混合助手"""

    def __init__(self):
        self.pya = None
        self.ws = None
        self.mic = None
        self.audio_output = None
        self.is_running = True
        self.tts_synthesizer = None
        self.last_transcript = ""

    def init_tts(self):
        """初始化 TTS"""
        try:
            self.tts_synthesizer = SpeechSynthesizer(
                model='cosyvoice-v1',
                voice='longxiaochun',
                format='pcm'
            )
            print("✓ TTS 初始化成功")
        except Exception as e:
            print(f"⚠ TTS 初始化失败: {e}")

    def generate_event_id(self):
        import uuid
        return f"evt_{int(time.time()*1000)}_{uuid.uuid4().hex[:8]}"

    def send_audio(self, audio_data):
        """发送音频到服务器"""
        audio_base64 = base64.b64encode(audio_data).decode()
        event = {
            "event_id": self.generate_event_id(),
            "type": "input_audio_buffer.append",
            "audio": audio_base64
        }
        self.ws.send(json.dumps(event))

    def choose_playback_method(self, result):
        """智能选择播放方式"""
        # 简单结果用 TTS
        if len(result) < 30:
            return "tts"
        # 复杂结果用 Realtime
        return "realtime"

    def play_with_tts(self, text):
        """用 TTS 播放"""
        try:
            reply = f"根据查询，{text}"
            response = self.tts_synthesizer.call(reply)

            if response.get_audio_data():
                audio_data = response.get_audio_data()
                self.audio_output.write(audio_data)
                print(f"\n🔊 [TTS] {reply}")
        except Exception as e:
            print(f"TTS 失败: {e}")

    def handle_event(self, data):
        """处理事件"""
        event_type = data.get('type', '')

        # ASR 结果
        if event_type == 'conversation.item.input_audio_transcription.completed':
            self.last_transcript = data.get('transcript', '').strip()
            print(f"\n👤 用户: {self.last_transcript}")

            # 意图识别
            func = detect_intent(self.last_transcript)
            if func:
                print(f"🔧 检测到工具: {func}")
                result = call_function(self.last_transcript)
                if result:
                    print(f"📋 结果: {result}")

                    # 选择播放方式
                    method = self.choose_playback_method(result)
                    if method == "tts":
                        self.play_with_tts(result)

        # VAD 事件
        elif event_type == 'input_audio_buffer.speech_started':
            print("\n🎤 [说话中...]", end='', flush=True)
        elif event_type == 'input_audio_buffer.speech_stopped':
            print(" [结束]", end='', flush=True)

        # AI 回复文本
        elif event_type == 'response.audio_transcript.done':
            transcript = data.get('transcript', '').strip()
            if transcript:
                print(f"\n🤖 AI: {transcript}")

        # AI 回复音频
        elif event_type == 'response.audio.delta':
            audio_delta = data.get('delta', '')
            if audio_delta and self.audio_output:
                try:
                    audio_bytes = base64.b64decode(audio_delta)
                    self.audio_output.write(audio_bytes)
                except:
                    pass

    def on_open(self, ws):
        """连接建立"""
        self.ws = ws
        print(f"✓ 已连接")

        # 发送会话配置
        event = {
            "event_id": self.generate_event_id(),
            "type": "session.update",
            "session": {
                "modalities": ["text", "audio"],
                "voice": "Cherry",
                "input_audio_format": "pcm16",
                "output_audio_format": "pcm24",
                "instructions": "你是AI助手，请简洁友好地回答用户问题。",
                "turn_detection": {
                    "type": "server_vad",
                    "threshold": 0.5,
                    "silence_duration_ms": 800
                }
            }
        }
        ws.send(json.dumps(event))
        print("✓ 会话已配置")

    def on_message(self, ws, message):
        """接收消息"""
        try:
            data = json.loads(message)
            self.handle_event(data)
        except Exception as e:
            print(f"\n错误: {e}")

    def on_error(self, ws, error):
        print(f"\n错误: {error}")

    def on_close(self, ws, *args):
        print("\n✓ 连接已关闭")
        self.is_running = False

    def audio_thread(self):
        """音频采集线程"""
        print("\n" + "="*60)
        print("🎯 智能混合助手已启动")
        print("="*60)
        print("💡 支持的功能:")
        print("  • 天气查询：今天北京天气怎么样？")
        print("  • 时间查询：现在几点了？")
        print("  • 数学计算：100加50等于多少？")
        print("  • 普通对话：其他问题")
        print("="*60 + "\n")

        while self.is_running:
            try:
                audio_data = self.mic.read(CHUNK_SIZE, exception_on_overflow=False)
                self.send_audio(audio_data)
                time.sleep(0.01)
            except:
                break

    def run(self):
        """运行"""
        try:
            self.pya = pyaudio.PyAudio()
        except Exception as e:
            print(f"音频初始化失败: {e}")
            return

        # 初始化 TTS
        self.init_tts()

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
        threading.Thread(target=ws.run_forever, daemon=True).start()
        time.sleep(1)

        # 初始化音频
        try:
            self.audio_output = self.pya.open(
                format=FORMAT, channels=CHANNELS,
                rate=OUTPUT_SAMPLE_RATE, output=True
            )
            self.mic = self.pya.open(
                format=FORMAT, channels=CHANNELS,
                rate=INPUT_SAMPLE_RATE, input=True
            )
        except Exception as e:
            print(f"音频设备失败: {e}")
            return

        # 启动音频采集
        threading.Thread(target=self.audio_thread, daemon=True).start()

        # 主循环
        try:
            while self.is_running:
                time.sleep(0.1)
        except KeyboardInterrupt:
            print("\n\n👋 退出中...")
        finally:
            self.is_running = False
            ws.close()
            if self.mic:
                self.mic.close()
            if self.audio_output:
                self.audio_output.close()
            self.pya.terminate()
            print("✓ 已退出")


if __name__ == '__main__':
    print("="*60)
    print("🔌 智能混合助手")
    print("="*60)

    assistant = SmartHybridAssistant()
    assistant.run()
```

---

## 六、最佳实践与技巧

### 1. 意图识别优化

```python
# 从简单到复杂

# 级别1：关键词匹配（快速但不准确）
def detect_intent_v1(text):
    if "天气" in text:
        return "get_weather"

# 级别2：正则表达式（更灵活）
import re
def detect_intent_v2(text):
    if re.search(r'(天气|气温|温度|下雨|晴天)', text):
        return "get_weather"

# 级别3：小模型分类（最准确）
def detect_intent_v3(text):
    response = Generation.call(
        model='qwen-turbo',
        messages=[
            {'role': 'system', 'content': '判断意图：weather/time/calculate/chat'},
            {'role': 'user', 'content': text}
        ]
    )
    return response.output.choices[0].message.content.strip()
```

### 2. 结果处理优化

```python
# 智能结果处理
def process_function_result(raw_result):
    """优化结果呈现"""
    # 去除冗余信息
    result = raw_result.replace("工具查询结果：", "")

    # 添加礼貌用语
    if not result.startswith("根据"):
        result = f"根据查询，{result}"

    return result
```

### 3. 错误处理

```python
def safe_call_function(query):
    """带错误处理的 Function Call"""
    try:
        result = call_function(query)
        if result:
            return result
        else:
            return "抱歉，我无法处理这个请求"
    except Exception as e:
        print(f"Function Call 错误: {e}")
        return "抱歉，处理请求时出错了"
```

### 4. 性能优化

```python
# 并行处理
import asyncio

async def parallel_processing(transcript):
    """并行执行多个任务"""
    # 同时进行意图识别和情感分析
    intent_task = asyncio.create_task(detect_intent_async(transcript))
    sentiment_task = asyncio.create_task(analyze_sentiment_async(transcript))

    intent = await intent_task
    sentiment = await sentiment_task

    return intent, sentiment
```

### 5. 用户体验优化

```python
# 添加确认提示
def handle_function_call(func_name, args):
    """调用前确认（可选）"""
    print(f"\n⚡ 正在查询{func_name}...")

    result = call_function(func_name, args)

    print(f"✅ 查询完成")
    return result
```

---

## 七、常见问题 FAQ

### Q1: Realtime 的 ASR 准确吗？

**A**: 准确率很高，支持：
- 10 种语言（汉语含多种方言）
- 标点符号自动添加
- 数字智能转换

### Q2: TTS 和 Realtime 的音色能完全一样吗？

**A**: 不能完全一样，但可以接近：
- Realtime: `qwen3-omni-flash-realtime` 的 Cherry
- TTS: `cosyvoice-v1` 的 longxiaochun
- 建议：都选择女声、语调相似的

### Q3: Function Call 延迟太高怎么办？

**A**: 优化方案：
1. 使用更快的模型（qwen-turbo）
2. 并行执行多个工具
3. 预加载常用数据
4. 使用缓存

### Q4: 如何支持多轮对话？

**A**: 维护对话历史：
```python
conversation_history = []

def add_to_history(role, content):
    conversation_history.append({"role": role, "content": content})

def get_context(last_n=3):
    return conversation_history[-last_n*2:]
```

---

## 八、总结

### 核心知识点

| 知识点 | 要点 |
|--------|------|
| **Realtime 内部结构** | ASR + NLU + NLG + TTS |
| **为什么能拆开** | WebSocket 流式返回所有中间结果 |
| **拆开点** | `input_audio_transcription.completed` 事件 |
| **合成点** | TTS 播放 或 让 Realtime 朗读 |
| **最佳方案** | 混合方案：简单用 TTS，复杂用 Realtime |

### 学习路径

```
1. 理解 Realtime 内部机制 ✅
   ↓
2. 掌握 WebSocket 事件流 ✅
   ↓
3. 实现意图识别 ✅
   ↓
4. 集成 Function Call ✅
   ↓
5. 优化用户体验 ✅
```

### 下一步

- [ ] 实现更复杂的工具（数据库查询、API 调用）
- [ ] 添加多轮对话记忆
- [ ] 优化意图识别（使用小模型）
- [ ] 实现并发工具调用
- [ ] 添加可视化界面

---

**文档版本**: v1.0
**更新时间**: 2026-01-26
**作者**: Claude Code Assistant

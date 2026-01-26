# WebSocket 原生模式示例

## 📖 模式简介

**WebSocket 原生模式** 直接使用 WebSocket 协议与阿里云服务通信，不依赖 DashScope SDK。

### 为什么使用原生模式？

| 优势 | 说明 |
|------|------|
| 🔧 **完全控制** | 完全掌控事件处理流程 |
| 📦 **轻量级** | 不依赖庞大的 SDK 库 |
| 🎯 **灵活定制** | 可根据需求自由修改 |
| 🔍 **调试友好** | 清晰看到所有原始事件 |

### 适用场景

| 场景 | 说明 |
|------|------|
| 🧪 原型开发 | 快速验证想法 |
| 🎓 学习研究 | 深入理解协议细节 |
| 🔧 特殊需求 | SDK 无法满足的定制需求 |
| 📱 嵌入式设备 | 资源受限的环境 |

---

## 🚀 快速开始

### 1. 安装依赖

```bash
# 在项目根目录执行
uv sync --extra websocket --extra audio
```

### 2. 配置环境变量

确保 `.env` 文件中已配置 API Key：

```bash
DASHSCOPE_API_KEY=sk-xxxxxxxxxxxx
REGION=cn
VOICE=Cherry
```

### 3. 运行程序

```bash
# 在项目根目录执行
uv run python websocket-native/main.py
```

---

## 🔌 连接流程

### 1. 建立 WebSocket 连接

```python
import websocket
import json

API_KEY = "your-api-key"
API_URL = "wss://dashscope.aliyuncs.com/api-ws/v1/realtime?model=qwen3-omni-flash-realtime"

headers = {
    "Authorization": f"Bearer {API_KEY}"
}

ws = websocket.WebSocketApp(
    API_URL,
    header=headers,
    on_open=on_open,
    on_message=on_message,
    on_error=on_error,
    on_close=on_close
)

ws.run_forever()
```

### 2. 发送会话配置

连接成功后，发送 `session.update` 事件：

```python
session_event = {
    "event_id": "unique-event-id",
    "type": "session.update",
    "session": {
        "modalities": ["text", "audio"],
        "voice": "Cherry",
        "input_audio_format": "pcm16",
        "output_audio_format": "pcm24",
        "instructions": "你是AI助手",
        "turn_detection": {
            "type": "server_vad",
            "threshold": 0.5,
            "silence_duration_ms": 800
        }
    }
}

ws.send(json.dumps(session_event))
```

### 3. 发送音频数据

```python
import base64

# 读取音频数据
audio_data = read_from_microphone()

# 发送到服务器
audio_event = {
    "event_id": "unique-event-id",
    "type": "input_audio_buffer.append",
    "audio": base64.b64encode(audio_data).decode()
}

ws.send(json.dumps(audio_event))
```

---

## 📡 事件协议

### 客户端事件（发送给服务端）

| 事件类型 | 用途 | 说明 |
|----------|------|------|
| `session.update` | 配置会话 | 设置音色、VAD 参数等 |
| `input_audio_buffer.append` | 添加音频 | 发送 Base64 编码的音频数据 |
| `input_audio_buffer.commit` | 提交音频 | Manual 模式使用，触发 AI 回复 |
| `input_image_buffer.append` | 添加图片 | 发送 Base64 编码的图片数据 |

### 服务端事件（从服务端接收）

| 事件类型 | 说明 |
|----------|------|
| `session.created` | 会话已创建 |
| `session.updated` | 会话配置已更新 |
| `input_audio_buffer.speech_started` | 检测到语音开始 |
| `input_audio_buffer.speech_stopped` | 检测到语音结束 |
| `input_audio_buffer.committed` | 音频缓冲区已提交 |
| `conversation.item.created` | 对话项已创建 |
| `conversation.item.input_audio_transcription.completed` | 用户语音转录完成 |
| `response.audio.delta` | AI 回复音频数据（流式） |
| `response.audio_transcript.delta` | AI 回复文本增量 |
| `response.audio_transcript.done` | AI 回复文本完成 |
| `response.done` | AI 响应完成 |

---

## 🧩 事件详解

### session.update

配置会话参数：

```json
{
    "event_id": "event_xxx",
    "type": "session.update",
    "session": {
        "modalities": ["text", "audio"],
        "voice": "Cherry",
        "input_audio_format": "pcm16",
        "output_audio_format": "pcm24",
        "instructions": "你是AI助手",
        "turn_detection": {
            "type": "server_vad",
            "threshold": 0.5,
            "silence_duration_ms": 800
        }
    }
}
```

### input_audio_buffer.append

发送音频数据：

```json
{
    "event_id": "event_xxx",
    "type": "input_audio_buffer.append",
    "audio": "base64_encoded_audio_data"
}
```

### input_audio_buffer.commit

提交音频缓冲区（Manual 模式）：

```json
{
    "event_id": "event_xxx",
    "type": "input_audio_buffer.commit"
}
```

### input_image_buffer.append

发送图片数据：

```json
{
    "event_id": "event_xxx",
    "type": "input_image_buffer.append",
    "image": "base64_encoded_image_data"
}
```

---

## 💡 高级用法

### 1. 添加图片输入

```python
def send_image(image_path):
    """发送本地图片"""
    with open(image_path, 'rb') as f:
        image_data = f.read()

    event = {
        "event_id": generate_event_id(),
        "type": "input_image_buffer.append",
        "image": base64.b64encode(image_data).decode()
    }
    ws.send(json.dumps(event))
```

### 2. 实现手动模式

```python
# 在会话配置中禁用 VAD
"turn_detection": None

# 用户按键时提交
def on_key_release():
    commit_event = {
        "event_id": generate_event_id(),
        "type": "input_audio_buffer.commit"
    }
    ws.send(json.dumps(commit_event))
```

### 3. 处理流式文本

```python
def on_message(ws, message):
    data = json.loads(message)
    event_type = data.get('type')

    if event_type == 'response.audio_transcript.delta':
        # 增量文本
        delta = data.get('delta', '')
        print(delta, end='', flush=True)

    elif event_type == 'response.audio_transcript.done':
        # 完成
        print()  # 换行
```

### 4. 自定义事件 ID

```python
import uuid

def generate_event_id():
    """生成唯一事件 ID"""
    return f"evt_{int(time.time())}_{uuid.uuid4().hex[:8]}"
```

---

## 🔄 完整事件流

```
客户端                                    服务端
   │                                         │
   │────── session.update ──────────────────>│
   │                                         │
   │<───── session.created ──────────────────│
   │                                         │
   │<───── session.updated ──────────────────│
   │                                         │
   │────── input_audio_buffer.append ────────>│ (持续)
   │                                         │
   │<───── input_audio_buffer.speech_started │
   │                                         │
   │────── input_audio_buffer.append ────────>│ (持续)
   │                                         │
   │<───── input_audio_buffer.speech_stopped │
   │                                         │
   │<───── input_audio_buffer.committed ─────│
   │                                         │
   │<───── conversation.item.created ────────│
   │                                         │
   │<───── response.audio.delta ─────────────│ (流式)
   │                                         │
   │<───── response.audio_transcript.delta ──│ (流式)
   │                                         │
   │<───── response.audio_transcript.done ───│
   │                                         │
   │<───── response.done ────────────────────│
```

---

## ⚠️ 常见问题

### Q1: 连接建立后立即断开

**A**: 检查以下几点：
1. API Key 是否正确
2. WebSocket URL 是否正确（注意 model 参数）
3. 网络连接是否正常

### Q2: 收不到音频数据

**A**: 确认：
1. 会话配置中 `modalities` 包含 `"audio"`
2. `output_audio_format` 设置正确
3. 音频输出流已正确初始化

### Q3: 如何实现重连机制？

**A**: 在 `on_close` 中添加重连逻辑：

```python
def on_close(ws, close_status_code, close_msg):
    print(f"连接关闭: {close_status_code} - {close_msg}")

    # 延迟后重连
    time.sleep(5)
    self.connect()
```

### Q4: 如何处理网络抖动？

**A**: 使用心跳机制：

```python
def keep_alive(self):
    """心跳线程"""
    while self.should_run:
        time.sleep(30)
        if self.is_connected:
            self.ws.ping()

# 启动心跳线程
threading.Thread(target=self.keep_alive, daemon=True).start()
```

---

## 📊 与 SDK 模式对比

| 特性 | WebSocket 原生 | DashScope SDK |
|------|----------------|---------------|
| 依赖 | websocket-client | dashscope |
| 代码量 | 较多 | 较少 |
| 控制力 | 完全控制 | 受限于 SDK |
| 维护性 | 需要自己维护 | SDK 统一维护 |
| 学习成本 | 较高 | 较低 |
| 适用场景 | 深度定制 | 快速开发 |

---

## 🔗 相关链接

- [返回主 README](../README.md)
- [VAD 模式示例](../vad-mode/README.md)
- [Manual 模式示例](../manual-mode/README.md)
- [WebSocket 协议文档](https://help.aliyun.com/zh/model-studio/developer-reference/realtime-multimodal)

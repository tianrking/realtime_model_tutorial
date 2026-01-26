# DIY 示例 - 从零实现 GLM-Realtime 实时语音对话

> 🎓 学习版示例：使用原生 WebSocket 协议从头实现与智谱 GLM-Realtime 的实时语音对话

## 📖 什么是 DIY 示例？

DIY 示例是一个**教学型代码**，展示如何不依赖官方 SDK，仅使用 `websocket-client` 和 `pyaudio` 从零开始实现与智谱 GLM-Realtime 模型的实时语音对话。

### 与官方 SDK 的区别

| 特性 | DIY 示例 | 官方 SDK |
|------|----------|----------|
| 依赖 | `websocket-client` + `pyaudio` | `aiohttp` + `pydantic` |
| 代码复杂度 | 高（需要自己处理所有事件） | 低（SDK 封装） |
| 类型安全 | ❌ 原始 dict | ✅ Pydantic 模型 |
| 学习价值 | ⭐⭐⭐⭐⭐ | ⭐⭐⭐ |
| 适用场景 | 深入理解协议 | 快速开发 |

---

## 🎯 你将学到什么

通过这个示例，你将完全理解：

1. **WebSocket 连接建立** - 如何建立带鉴权的 WebSocket 连接
2. **会话配置** - 如何设置音色、VAD、音频格式等参数
3. **音频数据传输** - 如何将麦克风数据编码为 WAV Base64 并发送
4. **事件处理** - 如何处理服务端返回的各种事件
5. **多线程编程** - 如何同时处理音频采集和网络通信

---

## 📋 代码结构分析

```
diy.py
│
├── 【配置区】
│   ├── API_KEY               # 从环境变量获取
│   ├── WS_URL                # WebSocket 地址
│   ├── 音频参数              # 采样率、声道、格式等
│   └── 会话配置              # 音色、温度、VAD 等
│
├── 【工具函数】
│   ├── generate_event_id()   # 生成唯一事件 ID
│   ├── audio_to_wav_base64() # PCM 转 WAV Base64
│   └── base64_to_pcm()       # Base64 转 PCM
│
├── 【客户端事件发送】
│   ├── send_session_update() # 发送会话配置
│   └── send_audio_buffer_append() # 发送音频数据
│
├── 【服务端事件处理】
│   └── EventHandler.handle() # 处理所有服务端事件
│       ├── 会话事件（session.created、session.updated）
│       ├── VAD 事件（speech_started、speech_stopped）
│       ├── 转录事件（input_audio_transcription）
│       ├── 文本事件（audio_transcript.delta）
│       ├── 音频事件（audio.delta）
│       └── 函数调用事件（function_call_arguments.done）
│
├── 【WebSocket 回调】
│   ├── on_open()    # 连接建立 + 发送会话配置
│   ├── on_message() # 接收消息并分发处理
│   ├── on_error()   # 错误处理
│   └── on_close()   # 连接关闭
│
├── 【客户端类】
│   └── GLMRealtimeClient
│       ├── setup_audio()     # 设置音频输入输出
│       ├── start_audio_capture() # 启动音频采集线程
│       ├── connect()         # 连接到服务器
│       └── disconnect()      # 断开连接
│
└── 【主程序】
    └── main() # 初始化客户端、处理信号、清理资源
```

---

## 🚀 快速开始

### 1. 安装依赖

```bash
# 安装 Python 依赖
pip install websocket-client pyaudio python-dotenv

# 如果 pyaudio 安装失败，需要先安装系统依赖

# Ubuntu/Debian
sudo apt-get install portaudio19-dev python3-pyaudio

# macOS
brew install portaudio

# CentOS/RHEL
sudo yum install portaudio-devel
```

### 2. 配置 API Key

```bash
# 方式一：设置环境变量
export ZHIPU_API_KEY="your_api_key"

# 方式二：使用 .env 文件
echo "ZHIPU_API_KEY=your_api_key" > .env
```

> 💡 **获取 API Key**：访问 [智谱 AI 开放平台](https://open.bigmodel.cn/apikeys)

### 3. 运行程序

```bash
cd /home/w0x7ce/Downloads/Realtime_DEMO/glm-realtime/DIY
python diy.py
```

### 4. 开始对话

程序启动后：
```
============================================================
🎯 对话已开始！
============================================================
💡 使用说明:
  • 直接对着麦克风说话
  • AI 会自动检测语音起止并回复
  • 按 Ctrl+C 退出程序
============================================================
```

---

## 🧪 测试指南

### 测试前检查清单

- [ ] 已安装 `pyaudio`
- [ ] 已设置 `ZHIPU_API_KEY` 环境变量
- [ ] 麦克风和扬声器连接正常
- [ ] 网络连接正常

### 测试步骤

#### 第一步：验证连接

运行程序后，应该看到：
```
============================================================
🔌 GLM-Realtime DIY 示例
============================================================
📍 地址: wss://open.bigmodel.cn/api/paas/v4/realtime
🎭 音色: tongtong
🌐 温度: 0.8
============================================================

正在连接服务器...

✓ 已连接到服务器
✓ 麦克风已打开 (16000Hz)
✓ 扬声器已打开 (24000Hz)
✓ 音频采集已启动
✓ 会话已创建
✓ 会话配置已更新
```

#### 第二步：测试语音输入

对着麦克风说话，应该看到：
```
🎤 [检测到语音...] [语音结束]
✓ 音频已提交
✓ 对话项已创建

👤 用户: 你好
```

#### 第三步：测试音频输出

除了看到文本，还能听到 AI 的语音回复：
```
🤖 AI 开始回复...
您好！请问有什么我可以帮助您的吗？
✓ 响应完成
```

#### 第四步：结束对话

按 `Ctrl+C` 退出程序：
```
👋 正在关闭连接...
✓ 连接已关闭
✓ 程序已退出，再见！
```

---

## 🔍 运行流程详解

### 完整事件流

```
用户启动程序
    │
    ▼
【步骤1】建立 WebSocket 连接
    │
    │──> on_open() 被调用
    │
    ▼
【步骤2】发送 session.update 事件
    │
    │──> 服务端返回 session.created
    │──> 服务端返回 session.updated
    │
    ▼
【步骤3】音频采集线程启动
    │
    │──> 持续从麦克风读取音频
    │──> 持续发送 input_audio_buffer.append
    │
    ▼
用户开始说话
    │
    ▼
服务端检测到语音
    │
    │──> 返回 input_audio_buffer.speech_started
    │──> 显示 🎤 [检测到语音...]
    │
    ▼
用户停止说话（静音 800ms）
    │
    ▼
服务端处理完成
    │
    │──> 返回 input_audio_buffer.speech_stopped
    │──> 返回 input_audio_buffer.committed
    │──> 返回 conversation.item.created
    │──> 返回 input_audio_transcription.completed
    │     (显示 👤 用户: ...)
    │
    ▼
【步骤4】AI 开始回复
    │
    │──> 返回 response.audio_transcript.delta (流式文本)
    │──> 返回 response.audio.delta (流式音频)
    │     (解码并播放音频)
    │
    ▼
回复完成
    │
    │──> 返回 response.audio_transcript.done
    │──> 返回 response.audio.done
    │──> 返回 response.done
    │
    ▼
回到待机状态，等待下次输入
```

---

## 🛠️ 代码核心逻辑解析

### 1. 连接建立（on_open）

```python
def on_open(self, ws):
    """连接建立后立即发送会话配置"""
    print("✓ 已连接到服务器")

    # 发送会话配置
    send_session_update(ws)

    # 启动音频采集线程
    self.start_audio_capture()
```

### 2. 会话配置（send_session_update）

```python
def send_session_update(ws):
    event = {
        "type": "session.update",
        "session": {
            "input_audio_format": "wav",
            "output_audio_format": "pcm",
            "modalities": ["text", "audio"],
            "voice": "tongtong",
            "turn_detection": {
                "type": "server_vad",
                "threshold": 0.5,
                "silence_duration_ms": 800
            }
        }
    }
    ws.send(json.dumps(event))
```

### 3. 音频发送（audio_capture_thread）

```python
def capture_thread():
    while is_running:
        # 从麦克风读取音频（100ms）
        audio_data = mic_stream.read(CHUNK_SIZE)

        # 转换为 WAV Base64 并发送
        send_audio_buffer_append(ws, audio_data)

        # 控制发送速率
        time.sleep(0.1)
```

### 4. 音频播放（on_message）

```python
def on_message(self, ws, message):
    data = json.loads(message)

    if data["type"] == "response.audio.delta":
        # 解码并播放音频
        audio_bytes = base64.b64decode(data["delta"])
        speaker_stream.write(audio_bytes)
```

---

## 🧩 可修改的配置

### 修改音色

```python
# 在配置区修改
VOICE = "female-tianmei"  # 甜美女性
```

| 音色代码 | 描述 |
|---------|------|
| `tongtong` | 女声（默认） |
| `female-tianmei` | 甜美女性 |
| `male-qn-daxuesheng` | 青年大学生 |
| `male-qn-jingying` | 精英青年 |
| `lovely_girl` | 萌萌女童 |
| `female-shaonv` | 少女 |

### 修改 VAD 灵敏度

```python
# 在 send_session_update 中修改
"turn_detection": {
    "threshold": 0.3,              # 降低阈值，更灵敏
    "silence_duration_ms": 500      # 缩短等待时间
}
```

### 修改为仅文本模式

```python
# 在 send_session_update 中修改
"modalities": ["text"],  # 去掉 "audio"
```

### 修改系统提示词

```python
"instructions": "你是一个幽默的AI助手，请用轻松愉快的方式回答问题。"
```

### 开启自动搜索

```python
"beta_fields": {
    "auto_search": True  # 开启内置搜索
}
```

---

## ⚠️ 常见问题

### Q1: 提示 "请安装 pyaudio"

**A**：需要先安装系统依赖：
```bash
# Ubuntu/Debian
sudo apt-get install portaudio19-dev python3-pyaudio

# macOS
brew install portaudio
```

### Q2: 连接失败

**A**：检查以下几点：
1. API Key 是否正确
2. 网络连接是否正常
3. 防火墙是否阻止 WebSocket 连接

### Q3: 听不到音频

**A**：确认：
1. 音量是否开启
2. `OUTPUT_SAMPLE_RATE` 设置是否正确（24000Hz）
3.扬声器是否正常工作

### Q4: VAD 不灵敏

**A**：调整 threshold 参数：
```python
"threshold": 0.3,  # 安静环境
"threshold": 0.7,  # 嘈杂环境
```

### Q5: 音频卡顿

**A**：调整帧大小：
```python
CHUNK_SIZE = 1600  # 减小到 50ms
FRAME_DURATION = 0.05
```

---

## 📚 扩展练习

掌握基础后，可以尝试：

1. **添加视频输入** - 实现 `input_audio_buffer.append_video_frame`
2. **实现 Client VAD** - 将 `turn_detection` 设为 `client_vad`，手动调用 `commit`
3. **添加可视化** - 使用 `matplotlib` 显示音频波形
4. **保存对话** - 将所有转录文本保存到文件
5. **函数调用** - 添加工具定义并处理函数调用事件

---

## 🔗 相关资源

- [智谱 AI 开放平台](https://open.bigmodel.cn/)
- [GLM-Realtime API 文档](https://open.bigmodel.cn/dev/api/rtav/GLM-Realtime)
- [官方 SDK](../glm-realtime-sdk/)
- [分析文档](../analysis/)

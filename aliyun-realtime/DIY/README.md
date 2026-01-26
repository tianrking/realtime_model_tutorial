# DIY 示例 - 从零实现实时语音对话

> 🎓 学习版示例：使用原生 WebSocket 协议从头实现 Qwen-Omni-Realtime 实时语音对话

## 📖 什么是 DIY 示例？

DIY 示例是一个**教学型代码**，展示如何不依赖 DashScope SDK，仅使用 `websocket-client` 从零开始实现与阿里云 Qwen-Omni-Realtime 模型的实时语音对话。

### 与其他示例的区别

| 特性 | DIY 示例 | VAD 模式 | Manual 模式 |
|------|----------|----------|-------------|
| 依赖 | 仅 `websocket-client` + `pyaudio` | `dashscope` + `pyaudio` | `dashscope` + `pynput` |
| 代码复杂度 | 高（需要自己处理所有事件） | 低（SDK 封装） | 中（SDK 封装） |
| 学习价值 | ⭐⭐⭐⭐⭐ | ⭐⭐ | ⭐⭐⭐ |
| 适用场景 | 深入理解协议 | 快速开发 | 定制交互 |

---

## 🎯 你将学到什么

通过这个示例，你将完全理解：

1. **WebSocket 连接建立** - 如何建立带鉴权的 WebSocket 连接
2. **会话配置** - 如何设置音色、VAD、音频格式等参数
3. **音频数据传输** - 如何将麦克风数据编码为 Base64 并发送
4. **事件处理** - 如何处理服务端返回的各种事件
5. **多线程编程** - 如何同时处理音频采集和网络通信

---

## 📋 代码结构分析

```
diy.py
│
├── 【配置区】
│   ├── API_KEY           # 从环境变量获取
│   ├── API_URL           # WebSocket 地址（含 model 参数）
│   └── 音频参数          # 采样率、声道、格式等
│
├── 【工具函数】
│   └── generate_event_id() # 生成唯一事件 ID
│
├── 【第三步：输入数据】
│   ├── send_audio_buffer_append()    # 发送音频
│   ├── send_audio_buffer_commit()    # 提交音频（Manual 模式）
│   └── send_image_buffer_append()    # 发送图片
│
├── 【第四步：接收响应】
│   └── handle_event() # 处理所有服务端事件
│       ├── 会话事件（session.created、session.updated）
│       ├── VAD 事件（speech_started、speech_stopped）
│       ├── 转录事件（input_audio_transcription）
│       ├── 文本事件（text.delta、audio_transcript.delta）
│       └── 音频事件（audio.delta）
│
├── 【WebSocket 回调】
│   ├── on_open()    # 连接建立 + 发送会话配置
│   ├── on_message() # 接收消息并分发处理
│   ├── on_error()   # 错误处理
│   └── on_close()   # 连接关闭
│
├── 【音频采集线程】
│   └── audio_capture_thread() # 持续读取麦克风并发送
│
└── 【主程序】
    └── main() # 初始化音频、启动线程、清理资源
```

---

## 🚀 快速开始

### 1. 安装依赖

```bash
# 在项目根目录执行
cd /home/w0x7ce/Downloads/Realtime_DEMO/aliyun-realtime

# 安装 WebSocket 和音频依赖
uv sync --extra websocket --extra audio
```

### 2. 配置 API Key

```bash
# 方式一：设置环境变量
export DASHSCOPE_API_KEY="sk-xxxxxxxxxxxx"

# 方式二：使用 .env 文件
echo "DASHSCOPE_API_KEY=sk-xxxxxxxxxxxx" > .env
```

> 💡 **获取 API Key**：访问 [阿里云百炼控制台](https://dashscope.console.aliyun.com/apiKey)

### 3. 运行程序

```bash
uv run python DIY/diy.py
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

- [ ] 已安装 `pyaudio`（如报错，需先安装系统依赖）
- [ ] 已设置 `DASHSCOPE_API_KEY` 环境变量
- [ ] 麦克风和扬声器连接正常
- [ ] 网络连接正常

### 系统依赖安装

如果 `pyaudio` 安装失败，需要先安装系统依赖：

| 系统 | 安装命令 |
|------|----------|
| macOS | `brew install portaudio` |
| Debian/Ubuntu | `sudo apt-get install portaudio19-dev python3-pyaudio` |
| CentOS | `sudo yum install portaudio-devel` |
| Windows | 通常无需额外操作 |

### 测试步骤

#### 第一步：验证连接

运行程序后，应该看到：
```
============================================================
🔌 Qwen-Omni-Realtime DIY 示例
============================================================
📍 地址: wss://dashscope.aliyuncs.com/api-ws/v1/realtime?model=qwen3-omni-flash-realtime
🎭 音色: Cherry
🌐 地域: CN
============================================================

正在连接服务器...

✓ 已连接到服务器: ...
✓ 已发送 session.update 事件，会话配置完成
✓ 会话已创建
✓ 会话配置已更新
```

#### 第二步：测试语音输入

对着麦克风说话，应该看到：
```
🎤 [检测到语音开始...] [语音结束]

✓ 音频已提交
✓ 对话项已创建

👤 用户: 你好

🤖 AI: 您好！请问有什么我可以帮助您的吗？
```

#### 第三步：测试音频输出

除了看到文本，还能听到 AI 的语音回复。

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
    │──> 显示 🎤 [检测到语音开始...]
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
def on_open(ws):
    # 连接成功后立即发送会话配置
    session_update_event = {
        "type": "session.update",
        "session": {
            "modalities": ["text", "audio"],  # 输出文本+音频
            "voice": "Cherry",                 # 音色
            "turn_detection": {                # 启用 VAD
                "type": "server_vad",
                "threshold": 0.5,
                "silence_duration_ms": 800
            }
        }
    }
    ws.send(json.dumps(session_update_event))
```

### 2. 音频发送（audio_capture_thread）

```python
def audio_capture_thread(mic, ws):
    while is_running:
        # 从麦克风读取音频（每次约 100ms）
        audio_data = mic.read(3200, exception_on_overflow=False)

        # 编码为 Base64 并发送
        send_audio_buffer_append(ws, audio_data)

        # 短暂休眠避免 CPU 占用过高
        time.sleep(0.01)
```

### 3. 事件处理（handle_event）

```python
def handle_event(data):
    event_type = data.get('type', '')

    if event_type == 'response.audio.delta':
        # 解码并播放音频
        audio_bytes = base64.b64decode(data['delta'])
        audio_output.write(audio_bytes)

    elif event_type == 'response.audio_transcript.done':
        # 显示 AI 回复文本
        print(f"🤖 AI: {data['transcript']}")
```

---

## 🧩 可修改的配置

### 修改音色

```python
# 在 on_open() 函数中修改
"voice": "Serena",  # 改为苏瑶
```

### 修改 VAD 灵敏度

```python
"threshold": 0.3,              # 降低阈值，更灵敏
"silence_duration_ms": 500,    # 缩短等待时间
```

### 修改为仅文本模式

```python
"modalities": ["text"],  # 去掉 "audio"
```

### 修改系统提示词

```python
"instructions": "你是一个幽默的AI助手，请用轻松愉快的方式回答问题。"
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
2. `OUTPUT_SAMPLE_RATE` 设置是否正确（Flash 模型为 24000）
3. `output_audio_format` 是否与模型匹配

### Q4: VAD 不灵敏

**A**：调整 threshold 参数：
```python
"threshold": 0.3,  # 安静环境
"threshold": 0.7,  # 嘈杂环境
```

### Q5: 如何仅输出文本？

**A**：修改 modalities：
```python
"modalities": ["text"],  # 仅文本
```

---

## 📚 扩展练习

掌握基础后，可以尝试：

1. **添加图片输入** - 实现 `send_image_buffer_append()` 调用
2. **实现 Manual 模式** - 将 `turn_detection` 设为 `null`，手动调用 `commit`
3. **添加可视化** - 使用 `matplotlib` 显示音频波形
4. **保存对话** - 将所有转录文本保存到文件
5. **多轮对话** - 维护对话历史，实现上下文记忆

---

## 🔗 相关资源

- [返回主 README](../README.md)
- [VAD 模式示例](../vad-mode/README.md)
- [Manual 模式示例](../manual-mode/README.md)
- [官方文档](https://help.aliyun.com/zh/model-studio/developer-reference/realtime-multimodal)

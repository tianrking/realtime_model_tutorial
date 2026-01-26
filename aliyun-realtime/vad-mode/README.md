# VAD 模式示例

## 📖 模式简介

**VAD（Voice Activity Detection）** 语音活动检测模式是最简单易用的实时对话模式。

### 工作原理

```
┌─────────────┐         ┌──────────────┐         ┌─────────────┐
│   用户说话   │────────>│  语音活动检测  │────────>│  AI 自动回复  │
└─────────────┘         └──────────────┘         └─────────────┘
     ▲                        │
     │                        ▼
   持续监听              检测语音起止
```

服务端会自动检测：
- 🔊 **语音开始** - 当检测到声音时触发
- 🔇 **语音结束** - 当静音超过设定时间时触发

### 适用场景

| 场景 | 说明 |
|------|------|
| 📞 智能客服 | 自动响应用户咨询 |
| 🎙️ 语音助手 | 类似 Siri/Alexa 的体验 |
| 👥 在线会议 | 实时语音转写和翻译 |
| 🎮 游戏配音 | NPC 与玩家实时对话 |

---

## 🚀 快速开始

### 1. 安装依赖

```bash
# 在项目根目录执行
uv sync --extra core --extra audio
```

### 2. 配置环境变量

确保 `.env` 文件中已配置 API Key：

```bash
DASHSCOPE_API_KEY=sk-xxxxxxxxxxxx
REGION=cn
MODEL=qwen3-omni-flash-realtime
VOICE=Cherry
```

### 3. 运行程序

```bash
# 在项目根目录执行
uv run python vad-mode/main.py
```

---

## ⚙️ 配置说明

### VAD 参数详解

```python
turn_detection={
    'type': 'server_vad',          # 固定值，启用服务端 VAD
    'threshold': 0.5,               # 检测阈值（0.0 - 1.0）
    'silence_duration_ms': 800      # 静音持续时间（毫秒）
}
```

#### threshold（检测阈值）

控制语音检测的灵敏度，值越小越灵敏：

| 环境场景 | 建议值 | 说明 |
|----------|--------|------|
| 🏠 安静室内 | `0.3 - 0.4` | 高灵敏度，轻声说话也能检测 |
| 🏢 办公室 | `0.5 - 0.6` | 默认值，平衡灵敏度和误触发 |
| 🚗 嘈杂环境 | `0.7 - 0.9` | 低灵敏度，避免噪音误触发 |

#### silence_duration_ms（静音时长）

判定语音结束的等待时间：

| 设置值 | 效果 | 适用场景 |
|--------|------|----------|
| 300-500ms | 快速响应，可能打断长句 | 快节奏对话 |
| 800ms（推荐） | 平衡响应速度和完整性 | 日常对话 |
| 1000-1500ms | 等待较长停顿，确保完整 | 演讲、朗读 |

### 完整会话配置

```python
conv.update_session(
    # 输出模态
    output_modalities=[MultiModality.AUDIO, MultiModality.TEXT],

    # 音色选择
    voice='Cherry',

    # 系统提示词
    instructions="你是AI客服，请专业友好地回答问题",

    # 输入音频格式（固定）
    input_audio_format='pcm16',

    # 输出音频格式
    # qwen3-omni-flash-realtime: pcm24
    # qwen-omni-turbo-realtime: pcm16
    output_audio_format='pcm24',

    # VAD 配置
    turn_detection={
        'type': 'server_vad',
        'threshold': 0.5,
        'silence_duration_ms': 800
    }
)
```

---

## 📡 事件流程

```
时间线
  │
  │  用户开始说话
  ├────────────────────────────────────────────>
  │                                              │
  │                                    ┌────────▼─────────┐
  │                                    │ speech_started   │
  │                                    │ 事件触发         │
  │                                    └──────────────────┘
  │                                              │
  │  持续发送音频数据                             │
  ├────────────────────────────────────────────>
  │                                              │
  │  用户停止说话（静音超过 800ms）               │
  ├────────────────────────────────────────────>
  │                                    ┌────────▼─────────┐
  │                                    │ speech_stopped   │
  │                                    │ 事件触发         │
  │                                    └──────────────────┘
  │                                              │
  │                                    ┌────────▼─────────┐
  │                                    │ audio_committed  │
  │                                    │ 音频已提交       │
  │                                    └──────────────────┘
  │                                              │
  │                                    ┌────────▼─────────┐
  │                                    │ response.audio   │
  │                                    │ .delta (流式)    │
  │                                    │ AI 开始回复      │
  │                                    └──────────────────┘
  │                                              │
  ▼                                              ▼
```

---

## 🎭 回调事件说明

| 事件类型 | 触发时机 | 处理方式 |
|----------|----------|----------|
| `session.created` | 会话创建成功 | 打印确认信息 |
| `session.updated` | 会话配置更新 | 打印确认信息 |
| `input_audio_buffer.speech_started` | 检测到语音开始 | 显示提示 |
| `input_audio_buffer.speech_stopped` | 检测到语音结束 | 显示提示 |
| `input_audio_buffer.committed` | 音频缓冲区已提交 | （可忽略） |
| `conversation.item.created` | 用户消息已创建 | （可忽略） |
| `response.audio.delta` | AI 回复音频数据 | 解码并播放 |
| `response.audio_transcript.done` | AI 回复文本完成 | 显示文本 |
| `conversation.item.input_audio_transcription.completed` | 用户语音转录完成 | 显示用户说的话 |
| `response.done` | AI 响应完成 | （可忽略） |

---

## 💡 使用技巧

### 1. 调整检测阈值

```python
# 安静环境：降低阈值，提高灵敏度
'threshold': 0.3

# 嘈杂环境：提高阈值，减少误触发
'threshold': 0.7
```

### 2. 调整响应速度

```python
# 快速响应（可能打断长句）
'silence_duration_ms': 300

# 等待完整表达
'silence_duration_ms': 1500
```

### 3. 自定义系统提示词

```python
INSTRUCTIONS = """
你是一个专业的客服代表。
- 请用友好、专业的语气回答
- 遇到不确定的问题，诚实告知
- 保持回复简洁，不超过50字
"""
```

### 4. 添加对话历史

```python
# 在初始化时设置
conv.update_session(
    ...,
    conversation_history=[
        {"role": "user", "content": "你好"},
        {"role": "assistant", "content": "你好！有什么可以帮助你的？"}
    ]
)
```

---

## ⚠️ 常见问题

### Q1: 麦克风没有声音

**A**: 检查以下几点：
1. 系统麦克风权限是否开启
2. 麦克风设备是否被其他程序占用
3. 运行 `python -m pyaudio` 查看可用设备

### Q2: AI 经常误触发

**A**: 尝试提高 threshold 值：
```python
'threshold': 0.7  # 从 0.5 提高到 0.7
```

### Q3: AI 回复被打断

**A**: 增加 silence_duration_ms：
```python
'silence_duration_ms': 1200  # 从 800ms 增加到 1200ms
```

### Q4: 音频播放有杂音

**A**: 可能原因：
1. 网络不稳定 - 检查网络连接
2. 采样率不匹配 - 确认 output_audio_format 设置正确
3. 设备问题 - 尝试更换扬声器/耳机

---

## 🔗 相关链接

- [返回主 README](../README.md)
- [Manual 模式示例](../manual-mode/README.md)
- [WebSocket 原生模式](../websocket-native/README.md)

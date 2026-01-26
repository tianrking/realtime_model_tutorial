# 阿里云 Qwen-Omni-Realtime 实时多模态模型示例

> 🎙️ 与 AI 进行实时语音对话，支持语音活动检测和手动控制两种模式

![Python](https://img.shields.io/badge/Python-3.10+-blue)
![License](https://img.shields.io/badge/License-MIT-green)

## 📖 项目简介

Qwen-Omni-Realtime 是通义千问推出的实时音视频聊天模型，本项目提供了多种接入方式的完整示例：

- **VAD 模式** - 语音活动检测，自动检测语音起止
- **Manual 模式** - 手动控制，按空格键说话
- **WebSocket 原生模式** - 使用原生 WebSocket 协议接入

## ✨ 主要特性

| 特性 | 说明 |
|------|------|
| 🎙️ 实时语音对话 | 毫秒级响应，流式音频输出 |
| 🌍 多语言支持 | 汉语（含方言）、英语、法语、德语等 10 种语言 |
| 🎭 多种音色 | 49 种音色可选（Cherry、Serena、Ethan 等） |
| 📸 图像理解 | 支持实时图像/视频输入 |
| 🔌 多种接入方式 | DashScope SDK 或原生 WebSocket |

## 🚀 快速开始

### 1. 安装 uv

```bash
# macOS/Linux
curl -LsSf https://astral.sh/uv/install.sh | sh

# Windows
powershell -c "irm https://astral.sh/uv/install.ps1 | iex"
```

### 2. 克隆项目并安装依赖

```bash
cd aliyun-realtime

# 安装完整依赖
uv sync --extra all

# 或只安装特定模式的依赖
uv sync --extra core --extra audio   # VAD 模式
uv sync --extra core --extra audio --extra manual  # Manual 模式
```

### 3. 配置 API Key

```bash
# 复制环境变量模板
cp .env.example .env

# 编辑 .env 文件，填入你的 API Key
# DASHSCOPE_API_KEY=sk-xxxxxxxxxxxx
```

### 4. 运行示例

```bash
# VAD 模式（自动检测语音）
uv run python vad-mode/main.py

# Manual 模式（按空格说话）
uv run python manual-mode/main.py

# WebSocket 原生模式
uv run python websocket-native/main.py
```

## 📁 项目结构

```
aliyun-realtime/
├── .env.example              # 环境变量模板
├── pyproject.toml            # uv 项目配置
├── README.md                 # 项目说明（本文件）
├── vad-mode/                 # VAD 模式示例
│   ├── main.py              # 主程序
│   └── README.md            # 详细说明
├── manual-mode/              # Manual 模式示例
│   ├── main.py              # 主程序
│   └── README.md            # 详细说明
└── websocket-native/         # WebSocket 原生模式
    ├── main.py              # 主程序
    └── README.md            # 详细说明
```

## 🎯 模式对比

| 特性 | VAD 模式 | Manual 模式 | WebSocket 原生 |
|------|----------|-------------|----------------|
| 触发方式 | 自动检测语音 | 按空格键控制 | 完全自定义 |
| 适用场景 | 语音通话、智能客服 | 按需对话、精确控制 | 深度定制 |
| 复杂度 | 简单 | 中等 | 较高 |
| 依赖 | core + audio | + manual | + websocket |

## 🎭 支持的音色

### 热门音色

| 音色名 | Voice 参数 | 特点 |
|--------|------------|------|
| 芊悦 | `Cherry` | 阳光积极、亲切自然小姐姐 ⭐推荐 |
| 苏瑶 | `Serena` | 温柔小姐姐 |
| 晨煦 | `Ethan` | 阳光温暖、活力朝气 |
| 千雪 | `Chelsie` | 二次元虚拟女友 |
| 茉兔 | `Momo` | 撒娇搞怪，逗你开心 |
| 十三 | `Vivian` | 拽拽的、可爱的小暴躁 |

> [完整音色列表](https://help.aliyun.com/zh/model-studio/developer-reference/realtime-multimodal) 共 49 种音色

## ⚙️ 配置说明

### 会话参数

```python
{
    "modalities": ["text", "audio"],      # 输出模态
    "voice": "Cherry",                     # 音色
    "input_audio_format": "pcm16",         # 输入格式
    "output_audio_format": "pcm24",        # 输出格式 (Flash: pcm24, Turbo: pcm16)
    "instructions": "你是AI助手...",       # 系统提示词
    "turn_detection": {                    # VAD 配置
        "type": "server_vad",
        "threshold": 0.5,                  # 检测阈值 (0-1)
        "silence_duration_ms": 800         # 静音持续时间
    }
}
```

### VAD 参数调整建议

| 环境 | threshold 建议值 |
|------|------------------|
| 安静室内 | 0.3 - 0.5 |
| 办公室 | 0.5 - 0.7 |
| 嘈杂环境 | 0.7 - 0.9 |

## 🌐 API 地址

| 地域 | WebSocket 地址 |
|------|----------------|
| 中国内地（北京） | `wss://dashscope.aliyuncs.com/api-ws/v1/realtime` |
| 国际（新加坡） | `wss://dashscope-intl.aliyuncs.com/api-ws/v1/realtime` |

## 📡 事件流

```
客户端                          服务端
   │                               │
   │───── session.update ────────>│  配置会话
   │<──── session.created ─────────│  会话已创建
   │                               │
   │───── input_audio_buffer.append ───────────────>│  发送音频
   │<──── input_audio_buffer.speech_started ─────────│  检测到语音开始
   │<──── input_audio_buffer.speech_stopped ─────────│  检测到语音结束
   │<──── input_audio_buffer.committed ──────────────│  音频已提交
   │<──── conversation.item.created ─────────────────│  消息已创建
   │<──── response.audio.delta (流式) ───────────────│  音频数据
   │<──── response.audio_transcript.done ────────────│  文本完成
   │<──── response.done ─────────────────────────────│  响应完成
```

## ⚠️ 注意事项

1. **会话时长限制**：单次 WebSocket 会话最长 120 分钟
2. **音频采样率**：输入 16kHz，输出 24kHz
3. **权限要求**：需要麦克风和扬声器权限
4. **系统依赖**：`pyaudio` 需要先安装系统库

### 系统依赖安装

| 系统 | 安装命令 |
|------|----------|
| macOS | `brew install portaudio` |
| Debian/Ubuntu | `sudo apt-get install portaudio19-dev python3-pyaudio` |
| CentOS | `sudo yum install portaudio-devel` |
| Windows | `pip install pyaudio` （通常无需额外操作） |

## 🔗 相关资源

- [官方文档](https://help.aliyun.com/zh/model-studio/developer-reference/realtime-multimodal)
- [DashScope SDK](https://github.com/aliyun/dashscope)
- [DashScope Python SDK 文档](https://dashscope.aliyun.com/docs)

## 📄 许可证

MIT License

## 🤝 贡献

欢迎提交 Issue 和 Pull Request！

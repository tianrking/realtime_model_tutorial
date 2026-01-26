# Realtime 模型方案合集

> 本项目收录多种 Realtime 实时语音对话模型的实现方案，为开发者提供一站式参考和集成指南。

![Python](https://img.shields.io/badge/Python-3.10+-blue)
![License](https://img.shields.io/badge/License-MIT-green)
![Contributors](https://img.shields.io/badge/Contributors-welcome-orange)

## 📖 项目简介

Realtime 模型是新一代实时多模态对话 AI，支持低延迟的语音输入输出，能够像人类一样进行自然流畅的对话。本项目汇集了国内外主流 Realtime 模型的完整实现方案，包括：

| 方案 | 提供商 | 支持语言 | 主要特性 |
|------|--------|----------|----------|
| **Qwen-Omni-Realtime** | 阿里云 | 中文、英语等 10 种语言 | 49 种音色、图像理解 |
| **GLM-Realtime** | 智谱 AI | 中文、英语 | Function Call、视频交互 |
| **豆包 Realtime** | 字节跳动 | 中文、英语 | 端到端、声音复刻、角色扮演、唱歌 |
| **OpenAI Realtime** | OpenAI | 多语言 | GPT-4o 音频、极低延迟 |
| **Gemini Live** | Google | 多语言 | Gemini 2.0 Flash、多模态 |
| **Grok Realtime** | xAI | 多语言 | Grok-2 实时语音、长上下文 |

## ✨ 主要特性

### 通用能力

- **超低延迟** - 毫秒级响应，流式音频输出
- **多模态输入** - 支持语音、图像、视频等多种输入方式
- **自然对话** - 自动语音活动检测（VAD），打断与续说
- **灵活集成** - 提供多种编程语言的 SDK

### 阿里云 Qwen-Omni-Realtime

- 49 种高品质音色（Cherry、Serena、Ethan 等）
- 支持方言识别
- 服务端 VAD，客户端无需复杂处理
- DashScope SDK 或原生 WebSocket 协议

### 智谱 GLM-Realtime

- 原生支持 Function Call
- 多语言 SDK（Python、Golang、TypeScript）
- 前端 React 组件开箱即用
- 完整的音频/视频处理示例

### 豆包 Realtime

- **端到端架构** - Audio → Latent Space → Audio，延迟 300-500ms
- **声音复刻** - SC/SC2.0 版本支持克隆音色（21 个官方音色）
- **角色扮演** - SC2.0 版本高质量角色演绎
- **唱歌能力** - O2.0 版本支持唱歌
- **外部 RAG** - 支持知识库注入
- **上下文管理** - 完整的 CRUD 操作
- **二进制协议** - 高效传输，比 JSON 节省 30-50% 带宽

### OpenAI Realtime

- **GPT-4o 音频** - 基于 GPT-4o 的原生音频理解与生成
- **极低延迟** - 毫秒级响应时间
- **Function Call** - 原生支持函数调用
- **WebSocket API** - 实时双向通信

### Gemini Live

- **Gemini 2.0 Flash** - Google 最新多模态模型
- **多模态输入** - 音频、视频、图像实时处理
- **流式响应** - 实时音频输出
- **Aurora 引擎** - 高品质语音合成

### Grok Realtime

- **Grok-2 模型** - xAI 最新实时语音模型
- **长上下文** - 支持超长对话历史
- **实时响应** - 低延迟音频交互
- **Twitter 集成** - 实时获取最新信息

## 🚀 快速开始

### 前置要求

- Python 3.10+
- uv（推荐）或 pip
- 麦克风和扬声器

### 安装 uv

```bash
# macOS/Linux
curl -LsSf https://astral.sh/uv/install.sh | sh

# Windows
powershell -c "irm https://astral.sh/uv/install.ps1 | iex"
```

### 选择方案

#### 方案一：阿里云 Qwen-Omni-Realtime

```bash
cd aliyun-realtime

# 安装完整依赖
uv sync --extra all

# 配置 API Key
echo "DASHSCOPE_API_KEY=sk-xxxxxxxxxxxx" > .env

# 运行示例
uv run python DIY/diy.py
```

#### 方案二：智谱 GLM-Realtime

```bash
cd glm-realtime/glm-realtime-sdk/python

# 使用 poetry 安装依赖
poetry install

# 配置 API Key
echo "ZHIPUAI_API_KEY=xxxxxxxxxxxx" > .env

# 运行示例
poetry run python samples/low_level_sample_server_vad.py
```

#### 方案三：豆包 Realtime

```bash
cd doubao-realtime/DIY

# 安装依赖
pip install websocket-client pyaudio python-dotenv

# 配置 API Key（从火山引擎控制台获取）
cat > .env << EOF
DOUBAO_APP_ID=your-app-id
DOUBAO_ACCESS_KEY=your-access-key
EOF

# 运行示例
python doubao_diy.py
```

#### 其他方案（敬请期待）

- **OpenAI Realtime** - [文档](https://platform.openai.com/docs/api-reference/realtime)
- **Gemini Live** - [文档](https://ai.google.dev/gemini-2.0-flash)
- **Grok Realtime** - [文档](https://docs.x.ai/)

## 📁 项目结构

```
Realtime_DEMO/
├── README.md                        # 本文件
├── .gitignore                       # Git 忽略配置
│
├── aliyun-realtime/                 # 阿里云 Qwen-Omni-Realtime 方案
│   ├── pyproject.toml               # uv 项目配置
│   ├── README.md                    # 详细说明
│   │
│   ├── DIY/                         # 从零实现的完整示例
│   │   ├── diy.py                   # 原生 WebSocket 实现
│   │   ├── README.md                # 详细使用指南
│   │   ├── FUNCTION_CALL.md         # Function Call 混合架构方案
│   │   └── LEARNING_SUMMARY.md      # Realtime 内部机制深度解析
│   │
│   ├── vad-mode/                    # VAD 自动模式示例
│   │   ├── main.py
│   │   └── README.md
│   │
│   ├── manual-mode/                 # 手动控制模式示例
│   │   ├── main.py
│   │   └── README.md
│   │
│   └── websocket-native/            # WebSocket 原生模式
│       ├── main.py
│       └── README.md
│
└── glm-realtime/                    # 智谱 GLM-Realtime 方案
    └── glm-realtime-sdk/
        ├── README.md                # 详细说明
        │
        ├── python/                  # Python SDK
        │   ├── rtclient/            # SDK 核心代码
        │   ├── samples/             # 示例代码
        │   │   ├── low_level_sample_audio.py
        │   │   ├── low_level_sample_function_call.py
        │   │   ├── low_level_sample_server_vad.py
        │   │   └── low_level_sample_video.py
        │   └── README.md
        │
        ├── golang/                  # Golang SDK
        │   ├── client/              # 客户端实现
        │   ├── events/              # 事件定义
        │   ├── samples/             # 示例代码
        │   └── README.md
        │
        └── frontend/                # TypeScript/前端 SDK
            ├── src/
            │   ├── components/      # React 组件
            │   ├── pages/           # 页面示例
            │   └── utils/           # 工具函数
            ├── package.json
            └── README.md
│
└── doubao-realtime/                 # 豆包 Realtime 方案
    ├── DIY/                         # DIY 示例
    │   ├── doubao_diy.py            # 完整实现（二进制协议）
    │   ├── README.md                # 详细使用指南
    │   ├── DEEP_ANALYSIS.md         # 深度技术分析
    │   └── .env.example             # 环境变量模板
    └── official/                    # 官方 SDK（参考实现）
        ├── config.py
        ├── protocol.py
        ├── realtime_dialog_client.py
        └── main.py
│
├── openai-realtime/                 # OpenAI Realtime 方案（敬请期待）
├── gemini-live/                     # Gemini Live 方案（敬请期待）
└── grok-realtime/                   # Grok Realtime 方案（敬请期待）
```

## 🎯 方案对比

### 适用场景

| 场景 | 推荐方案 | 理由 |
|------|----------|------|
| 中文语音助手 | Qwen-Omni-Realtime | 音色丰富、识别准确 |
| 需要 Function Call | GLM-Realtime / OpenAI | 原生支持，无需额外处理 |
| 虚拟女友/男友 | 豆包 Realtime SC2.0 | 角色扮演+声音复刻 |
| 音乐陪伴 | 豆包 Realtime O2.0 | 唱歌能力 |
| 企业知识库 | 豆包 Realtime O / Gemini Live | 外部 RAG |
| 英文对话 | OpenAI Realtime / Gemini Live | GPT-4o / Gemini 2.0 |
| Twitter 集成 | Grok Realtime | 实时获取最新信息 |
| 快速原型开发 | Qwen-Omni-Realtime | DashScope SDK 封装完善 |
| Web 应用集成 | GLM-Realtime | 提供完整的 TypeScript SDK |
| 深度定制 | Qwen-Omni-Realtime DIY | 协议透明，可控性强 |
| 多模态交互 | Gemini Live / OpenAI | 视频+音频实时处理 |

### 技术对比

| 特性 | Qwen-Omni | GLM | 豆包 | OpenAI | Gemini | Grok |
|------|-----------|-----|------|--------|--------|------|
| 延迟 | < 500ms | < 500ms | 300-500ms | ~300ms | ~300ms | ~400ms |
| 架构 | 端到端 | 端到端 | 端到端 | 端到端 | 端到端 | 端到端 |
| 音色数量 | 49 种 | 多种 | 4+21 种 | 多种 | 多种 | 多种 |
| 声音复刻 | ❌ | ❌ | ✅ | ❌ | ❌ | ❌ |
| 角色扮演 | ❌ | ❌ | ✅ | ❌ | ❌ | ❌ |
| 唱歌 | ❌ | ❌ | ✅ | ❌ | ❌ | ❌ |
| Function Call | 混合 | ✅ | ❌ | ✅ | ✅ | ✅ |
| 外部 RAG | ❌ | ❌ | ✅ | ❌ | ✅ | ❌ |
| 多模态 | ✅ | ✅ | ❌ | ✅ | ✅ | ✅ |
| 协议 | JSON | JSON | 二进制 | JSON | JSON | JSON |
| SDK 语言 | Python | 多语言 | Python | 多语言 | 多语言 | 多语言 |
| 协议效率 | ⭐⭐⭐ | ⭐⭐⭐ | ⭐⭐⭐⭐⭐ | ⭐⭐⭐ | ⭐⭐⭐ | ⭐⭐⭐ |

## 📚 学习路径

### 初学者

1. 阅读 [aliyun-realtime/DIY/README.md](aliyun-realtime/DIY/README.md)
2. 运行 DIY 示例，理解完整事件流
3. 阅读 [LEARNING_SUMMARY.md](aliyun-realtime/DIY/LEARNING_SUMMARY.md) 深入理解原理

### 进阶开发者

1. 阅读 [FUNCTION_CALL.md](aliyun-realtime/DIY/FUNCTION_CALL.md) 了解混合架构
2. 参考 GLM Realtime 的 Function Call 实现
3. 根据业务需求选择合适的方案

### 集成到生产环境

1. 选择合适的 SDK（Python/Golang/TypeScript）
2. 根据场景选择 VAD 或 Manual 模式
3. 实现错误处理和重连机制
4. 添加日志和监控

## 🔗 相关资源

### 官方文档

- [阿里云 Qwen-Omni-Realtime 文档](https://help.aliyun.com/zh/model-studio/developer-reference/realtime-multimodal)
- [智谱 GLM-Realtime 文档](https://open.bigmodel.cn/dev/api/rtav/GLM-Realtime)
- [豆包 Realtime 文档](https://www.volcengine.com/docs/6561/100017)
- [OpenAI Realtime API 文档](https://platform.openai.com/docs/api-reference/realtime)
- [Gemini Live API 文档](https://ai.google.dev/gemini-2.0-flash)
- [Grok API 文档](https://docs.x.ai/)
- [DashScope SDK](https://github.com/aliyun/dashscope)

### 获取 API Key

| 平台 | 地址 |
|------|------|
| 阿里云百炼 | https://dashscope.console.aliyun.com/apiKey |
| 智谱开放平台 | https://open.bigmodel.cn/usercenter/apikeys |
| 火山引擎 | https://console.volcengine.com/speech/service |
| OpenAI | https://platform.openai.com/api-keys |
| Google AI | https://aistudio.google.com/app/apikey |
| xAI | https://console.x.ai/ |

## ⚠️ 注意事项

1. **会话时长限制**：单次 WebSocket 会话最长 120 分钟
2. **API Key 安全**：请勿将 API Key 提交到代码仓库
3. **音频采样率**：输入通常为 16kHz，输出根据模型而定（16-24kHz）
4. **网络要求**：稳定的网络连接，延迟建议 < 100ms
5. **资源占用**：音频处理需要一定的 CPU 和内存资源

## 🤝 贡献指南

欢迎贡献更多 Realtime 方案！

### 添加新方案

1. 在根目录创建新的方案文件夹
2. 添加完整的 README 和示例代码
3. 更新本 README 的方案列表
4. 提交 Pull Request

### 方案要求

- 完整的中文文档
- 可运行的示例代码
- 清晰的项目结构
- 必要的注释说明

## 📄 许可证

MIT License

---

**快速链接**：[Aliyun Realtime](aliyun-realtime/) | [GLM Realtime](glm-realtime/) | [豆包 Realtime](doubao-realtime/) | OpenAI Realtime | Gemini Live | Grok Realtime

**问题反馈**：欢迎提交 Issue

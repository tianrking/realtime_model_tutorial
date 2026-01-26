# StepFun Realtime DIY 示例

阶跃星辰实时语音对话模型 - 端到端语音交互方案

## 模型介绍

StepFun Realtime API 是基于千亿参数端到端语音大模型 Step-1o-Audio 构建的实时交互式语音接口。

### 可用模型

| 模型 | 特点 |
|------|------|
| **step-1o-audio** | 第一代端到端语音，支持语音生成，多样音色 |
| **step-audio-2** | 支持中文普通话、方言、英语、日语，理解环境声音、情绪、音乐 |
| **step-audio-2-mini** | 轻量版本，推理更快，资源消耗更少 |

### 核心特点

- **实时低延迟** - 百毫秒级响应
- **双向打断机制** - 支持用户随时打断 AI 对话
- **多模态输入输出** - 灵活支持语音、文本混合形式
- **声音特征深度理解** - 把握音色、韵律、方言和个性化口语表达
- **情感智能** - 识别语气语调中的情绪信息
- **内置 Tool Call** - 支持网络搜索、知识库检索

## 快速开始

### 1. 安装依赖

```bash
pip install websocket-client pyaudio python-dotenv
```

### 2. 配置 API Key

创建 `.env` 文件：

```bash
cd stepfun-realtime/DIY
cat > .env << EOF
STEPFUN_API_KEY=your-api-key-here
EOF
```

获取 API Key：https://platform.stepfun.com/

### 3. 运行示例

```bash
python stepfun_diy.py
```

## 使用说明

1. **直接对着麦克风说话** - AI 会自动检测语音起止
2. **可以随时打断** - 在 AI 说话时随时说话会自动打断
3. **按 Ctrl+C 退出** - 优雅关闭连接

## 音频配置

| 参数 | 值 |
|------|-----|
| 输入采样率 | 24000 Hz |
| 输出采样率 | 24000 Hz |
| 声道 | 单声道 (1) |
| 格式 | PCM16 |

## 可用音色

- `alloy` - 默认音色
- `ash` - Ash 音色
- `ballad` - Ballad 音色
- `coral` - Coral 音色
- `echo` - Echo 音色
- `sage` - Sage 音色
- `shimmer` - Shimmer 音色
- `verse` - Verse 音色

## API 事件

### 客户端事件

| 事件类型 | 说明 |
|----------|------|
| `session.update` | 更新会话配置 |
| `input_audio_buffer.append` | 追加音频数据 |
| `conversation.item.create` | 创建对话项 |
| `response.create` | 创建响应 |

### 服务端事件

| 事件类型 | 说明 |
|----------|------|
| `session.created` | 会话已创建 |
| `session.updated` | 会话已更新 |
| `input_audio_buffer.speech_started` | 检测到语音开始 |
| `input_audio_buffer.speech_stopped` | 检测到语音结束 |
| `response.created` | 响应已创建 |
| `response.text.delta` | 文本增量输出 |
| `response.audio.delta` | 音频增量输出 |
| `response.done` | 响应完成 |

## 高级功能

### Tool Call

支持内置工具和自定义函数调用：

```python
# 在 session.update 中配置工具
{
    "tools": [
        {
            "type": "web_search",  # 网络搜索
            "function": {
                "description": "网络搜索工具",
                "options": {
                    "top_k": 5,
                    "timeout_seconds": 3
                }
            }
        },
        {
            "type": "retrieval",  # 知识库检索
            "function": {
                "description": "知识库检索工具",
                "options": {
                    "vector_store_id": "your-vector-store-id"
                }
            }
        }
    ]
}
```

### 自定义 VAD

```python
{
    "turn_detection": {
        "type": "server_vad",
        "threshold": 0.5,
        "prefix_padding_ms": 300,
        "silence_duration_ms": 500
    }
}
```

## 相关资源

- [StepFun Realtime API 文档](https://platform.stepfun.com/docs)
- [实时对话开发指南](https://platform.stepfun.com/docs/guides/realtime)
- [获取 API Key](https://platform.stepfun.com/)

## 注意事项

1. **会话时长限制**：单次 WebSocket 会话最长 30 分钟
2. **API Key 安全**：请勿将 API Key 提交到代码仓库
3. **网络要求**：稳定的网络连接，延迟建议 < 100ms
4. **音频采样率**：推荐使用 24kHz 采样率

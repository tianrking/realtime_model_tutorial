# 阿里云 Qwen-Omni-Realtime 实时多模态模型示例

## 简介

Qwen-Omni-Realtime 是通义千问推出的实时音视频聊天模型，支持：
- 实时语音对话（文本+音频输出）
- 实时图像/视频理解
- 10 种语言支持（含多种方言）
- 49 种音色可选

## 快速开始

### 1. 安装依赖

```bash
pip install -r requirements.txt
```

**注意**: `pyaudio` 可能需要先安装系统依赖：

| 系统 | 安装命令 |
|------|----------|
| macOS | `brew install portaudio` |
| Debian/Ubuntu | `sudo apt-get install portaudio19-dev python3-pyaudio` |
| CentOS | `sudo yum install portaudio-devel` |
| Windows | `pip install pyaudio` |

### 2. 配置 API Key

```bash
export DASHSCOPE_API_KEY="your-api-key-here"
```

或在代码中直接设置：
```python
dashscope.api_key = "sk-xxx"
```

### 3. 运行示例

**VAD 模式**（自动检测语音起止）：
```bash
python qwen_omni_realtime_demo.py
```

**Manual 模式**（按空格键说话）：
```bash
python qwen_omni_manual_mode.py
```

## 两种模式对比

| 特性 | VAD 模式 | Manual 模式 |
|------|----------|-------------|
| 触发方式 | 自动检测语音 | 按空格键控制 |
| 适用场景 | 语音通话、客服 | 按需对话、精确控制 |
| 配置 | `turn_detection: server_vad` | `turn_detection: null` |

## 支持的音色

| 音色名 | voice 参数 | 特点 |
|--------|------------|------|
| 芊悦 | Cherry | 阳光积极、亲切自然小姐姐 |
| 苏瑶 | Serena | 温柔小姐姐 |
| 晨煦 | Ethan | 阳光温暖、活力朝气 |
| 千雪 | Chelsie | 二次元虚拟女友 |
| 茉兔 | Momo | 撒娇搞怪，逗你开心 |
| 十三 | Vivian | 拽拽的、可爱的小暴躁 |
| 月白 | Moon | 率性帅气 |
| 四月 | Maia | 知性与温柔 |

> 更多音色请查看官方文档

## 配置说明

### 会话参数

| 参数 | 说明 |
|------|------|
| `modalities` | 输出模态：`["text"]` 或 `["text", "audio"]` |
| `voice` | 音色名称 |
| `input_audio_format` | 输入音频格式：`pcm16` |
| `output_audio_format` | 输出音频格式：`pcm24` (Flash) 或 `pcm16` (Turbo) |
| `instructions` | 系统提示词 |
| `turn_detection` | VAD 配置或 `null`（手动模式） |

### VAD 参数

| 参数 | 默认值 | 说明 |
|------|--------|------|
| `threshold` | 0.5 | 检测阈值（0-1），嘈杂环境增大 |
| `silence_duration_ms` | 800 | 静音持续时间后触发响应 |

## API 地址

| 地域 | WebSocket 地址 |
|------|----------------|
| 中国内地（北京） | `wss://dashscope.aliyuncs.com/api-ws/v1/realtime` |
| 国际（新加坡） | `wss://dashscope-intl.aliyuncs.com/api-ws/v1/realtime` |

## 事件流

```
客户端                          服务端
   │                               │
   │───── session.update ────────>│
   │<──── session.created ─────────│
   │                               │
   │───── input_audio_buffer.append (持续) ─────>│
   │<──── input_audio_buffer.speech_started ─────│
   │<──── input_audio_buffer.speech_stopped ─────│
   │<──── input_audio_buffer.committed ───────────│
   │<──── conversation.item.created ──────────────│
   │<──── response.audio.delta (持续流式) ────────│
   │<──── response.audio_transcript.done ─────────│
   │<──── response.done ──────────────────────────│
```

## 注意事项

1. 单次 WebSocket 会话最长 120 分钟
2. 音频采样率：输入 16kHz，输出 24kHz
3. 需要有效的麦克风和扬声器权限

## 相关资源

- [官方文档](https://help.aliyun.com/zh/model-studio/)
- [DashScope SDK](https://github.com/aliyun/dashscope)

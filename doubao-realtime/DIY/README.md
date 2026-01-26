# 豆包 Realtime DIY 示例

> 字节跳动豆包端到端实时语音大模型 - 从零实现完整语音对话

## 📖 什么是豆包 Realtime？

豆包端到端实时语音大模型是字节跳动推出的**端到端语音对话解决方案**，与传统的 ASR + LLM + TTS 级联方案不同，豆包采用端到端模型，直接从音频到音频，大幅降低延迟。

### 核心特点

| 特性 | 说明 |
|------|------|
| **端到端架构** | Audio → Latent Space → Audio，减少中间环节 |
| **超低延迟** | 300-500ms 端到端响应 |
| **声音复刻** | SC/SC2.0 版本支持克隆音色 |
| **角色扮演** | SC2.0 版本支持高质量角色演绎 |
| **唱歌能力** | O2.0 版本支持唱歌 |
| **外部 RAG** | 支持知识库注入 |
| **上下文管理** | 完整的 CRUD 操作 |

### 与其他方案对比

| 功能 | 豆包 | 阿里云 Qwen-Omni | 智谱 GLM |
|------|------|-----------------|----------|
| 端到端架构 | ✅ | ✅ | ✅ |
| 声音复刻 | ✅ | ❌ | ❌ |
| 角色扮演 | ✅ | ❌ | ❌ |
| 唱歌 | ✅ | ❌ | ❌ |
| Function Call | ❌ | ❌ | ✅ |
| 协议 | 二进制 | JSON | JSON |

## 🎯 模型版本

| 版本 | 音色类型 | 特点 | 适用场景 |
|------|----------|------|----------|
| **O** | 4 个精品音色 | 基础版本，稳定可靠 | 通用语音助手 |
| **O2.0** | 4 个精品音色 | 唱歌能力增强、热修复 | 音乐陪伴、娱乐 |
| **SC** | 21 个克隆音色 | 声音复刻 1.0 | 定制化对话 |
| **SC2.0** | 克隆音色 2.0 | 角色演绎提升 | 高质量角色扮演 |

**O/O2.0 精品音色：**

```python
"zh_female_vv_jupiter_bigtts"        # vv（活泼灵动女声）
"zh_female_xiaohe_jupiter_bigtts"    # xiaohe（甜美活泼，台湾口音）
"zh_male_yunzhou_jupiter_bigtts"     # yunzhou（清爽沉稳男声）
"zh_male_xiaotian_jupiter_bigtts"    # xiaotian（清爽磁性男声）
```

## 📋 项目结构

```
doubao-realtime/DIY/
├── doubao_diy.py           # 主程序（完整实现）
├── README.md               # 本文件
├── DEEP_ANALYSIS.md        # 深度技术分析
└── .env.example            # 环境变量模板
```

## 🚀 快速开始

### 1. 安装依赖

```bash
# 在项目根目录执行
cd /home/w0x7ce/Downloads/Realtime_DEMO/doubao-realtime/DIY

# 安装 Python 依赖
pip install websocket-client pyaudio python-dotenv
```

### 2. 配置 API Key

```bash
# 复制环境变量模板
cp .env.example .env

# 编辑 .env 文件，填入你的配置
# DOUBAO_APP_ID=your-app-id
# DOUBAO_ACCESS_KEY=your-access-key
```

**获取配置：**
访问 [火山引擎控制台](https://console.volcengine.com/speech/service) 获取 APP ID 和 Access Key

### 3. 运行程序

```bash
python doubao_diy.py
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
  • 可以随时打断 AI 的说话
  • 按 Ctrl+C 退出程序
============================================================
```

## 🔧 核心代码解析

### 二进制协议实现

豆包 Realtime API 使用自定义二进制协议，而非 JSON：

```python
def build_binary_frame(event_id, payload, session_id=None, is_audio=False):
    """
    构造二进制协议帧

    协议结构：
    ┌────────────────────────────────────────────────────────┐
    │              Header (4 bytes)                           │
    ├────────────────────────────────────────────────────────┤
    │  Protocol Version (4bit) │ Header Size (4bit)          │
    │  Message Type (4bit)     │ Flags (4bit)                │
    │  Serialization (4bit)    │ Compression (4bit)          │
    │  Reserved (1 byte)                                   │
    ├────────────────────────────────────────────────────────┤
    │  Optional (Variable)                                   │
    │  - event_id (4 bytes)                                  │
    │  - session_id_size (4 bytes) + session_id             │
    ├────────────────────────────────────────────────────────┤
    │  Payload Size (4 bytes)                               │
    ├────────────────────────────────────────────────────────┤
    │  Payload (Variable)                                    │
    └────────────────────────────────────────────────────────┘
    """
    # 判断消息类型
    if is_audio:
        message_type = MessageType.AUDIO_REQUEST
        serialization = Serialization.RAW
    else:
        message_type = MessageType.CLIENT_REQUEST
        serialization = Serialization.JSON

    # 序列化 payload
    if isinstance(payload, dict):
        payload_bytes = json.dumps(payload, ensure_ascii=False).encode('utf-8')
    else:
        payload_bytes = payload

    # 构建 Header
    byte_0 = 0x11  # 版本 0b0001, 头大小 0b0001
    flags = 0b0100  # 携带 event_id
    byte_1 = (message_type << 4) | flags
    byte_2 = (serialization << 4) | 0b0000  # 无压缩
    byte_3 = 0x00  # 保留

    header = bytes([byte_0, byte_1, byte_2, byte_3])

    # 构建 Optional
    optional_parts = [struct.pack('<i', event_id)]  # event_id

    if session_id:
        session_id_bytes = session_id.encode('utf-8')
        optional_parts.append(struct.pack('<i', len(session_id_bytes)))
        optional_parts.append(session_id_bytes)

    optional = b''.join(optional_parts)

    # 完整帧
    frame = header + optional + struct.pack('<i', len(payload_bytes)) + payload_bytes

    return frame
```

### 会话配置

```python
def send_start_session(ws, bot_name="豆包", system_role="", speaking_style="",
                       dialog_id="", model="O"):
    """
    发送 StartSession 事件

    Args:
        model: 模型版本
               - O: 基础版本（精品音色）
               - SC: 声音复刻版本
               - 1.2.1.0: O2.0（唱歌能力）
               - 2.2.0.0: SC2.0（角色演绎提升）
    """
    payload = {
        "asr": {
            "extra": {
                "end_smooth_window_ms": 1500,  # 判断用户说话停止的时间
                "enable_custom_vad": False,
                "enable_asr_twopass": False
            }
        },
        "dialog": {
            "bot_name": bot_name,
            "system_role": system_role,  # O 版本
            "speaking_style": speaking_style,  # O 版本
            "character_manifest": "",  # SC 版本
            "dialog_id": dialog_id,  # 接续历史对话
            "location": {  # 位置信息（可选）
                "city": "北京",
                "country": "中国"
            },
            "extra": {
                "strict_audit": True,  # 安全审核
                "enable_volc_websearch": False,  # 联网搜索
                "enable_music": False,  # 唱歌能力（O2.0）
                "input_mod": "keep_alive",  # 静音保活
                "model": model
            }
        }
    }

    frame = build_binary_frame(EventID.START_SESSION, payload, session_id=session_id)
    ws.send(frame, websocket.ABNF.OPCODE_BINARY)
```

### 打断功能实现

```python
class AudioPlayer:
    """音频播放器，支持打断"""

    def __init__(self):
        self.playing = False
        self.interrupted = False
        self.buffer = []
        self.lock = threading.Lock()

    def stop_playing(self):
        """停止播放（打断）"""
        with self.lock:
            self.playing = False
            self.interrupted = True
            self.buffer.clear()

# 事件处理
def handle_event(data):
    event_id = data.get('event_id', 0)

    if event_id == EventID.ASR_INFO:
        # 检测到用户开始说话，打断当前播放
        print("\n🎤 [用户开始说话...]")
        player.stop_playing()  # 打断播放

    elif event_id == EventID.TTS_RESPONSE:
        # 音频数据，添加到缓冲区
        audio_data = data.get('payload')
        player.add_audio(audio_data)
```

## 📊 事件流程

### 标准语音对话流程

```
客户端                          服务端
   │                               │
   │───── StartConnection ───────>│  (1) 建立连接
   │<──── ConnectionStarted ───────│  (50)
   │                               │
   │───── StartSession ──────────>│  (100) 创建会话
   │<──── SessionStarted ──────────│  (150) 返回 dialog_id
   │                               │
   │───── TaskRequest (音频) ─────>│  (200) 发送语音
   │                              │
   │<──── ASRInfo ─────────────────│  (450) 检测到首字 [打断]
   │<──── ASRResponse (流式) ──────│  (451) 识别文字...
   │<──── ASREnded ────────────────│  (459) 识别完成
   │                              │
   │<──── TTSSentenceStart ────────│  (350) 开始合成
   │<──── ChatResponse ────────────│  (550) 回复文本
   │<──── TTSResponse (音频) ──────│  (352) 流式音频...
   │<──── TTSEnded ────────────────│  (359) 合成结束
   │<──── ChatEnded ───────────────│  (559) 回复结束
```

### 文本合成流程（ChatTTSText）

```python
# 等待 ASR 识别结束后发送
# 第1包
send_chat_tts_text(ws, "今天", start=True, end=False)

# 第2包
send_chat_tts_text(ws, "是", start=False, end=False)

# 第3包（结束）
send_chat_tts_text(ws, "", start=False, end=True)
```

## 🎚️ 高级功能

### 1. 外部 RAG（知识库注入）

```python
# 仅 O 版本支持
def send_rag_text(ws, rag_data):
    """
    注入外部检索结果

    Args:
        rag_data: 检索结果列表
        [
            {"title": "标题", "content": "内容"},
            ...
        ]
    """
    payload = {
        "external_rag": json.dumps(rag_data, ensure_ascii=False)
    }
    frame = build_binary_frame(EventID.CHAT_RAG_TEXT, payload, session_id=session_id)
    ws.send(frame, websocket.ABNF.OPCODE_BINARY)
```

### 2. 上下文管理

```python
# 添加上下文
def add_context(ws, question, answer):
    payload = {
        "items": [
            {"role": "user", "text": question},
            {"role": "assistant", "text": answer}
        ]
    }
    frame = build_binary_frame(EventID.CONVERSATION_CREATE, payload, session_id=session_id)
    ws.send(frame, websocket.ABNF.OPCODE_BINARY)

# 查询上下文（最近20轮）
def query_context(ws):
    payload = {"items": []}  # 空数组表示查询全部
    frame = build_binary_frame(EventID.CONVERSATION_RETRIEVE, payload, session_id=session_id)
    ws.send(frame, websocket.ABNF.OPCODE_BINARY)

# 删除上下文
def delete_context(ws, item_id):
    payload = {"items": [{"item_id": item_id}]}
    frame = build_binary_frame(EventID.CONVERSATION_DELETE, payload, session_id=session_id)
    ws.send(frame, websocket.ABNF.OPCODE_BINARY)
```

### 3. 联网搜索

```python
payload = {
    "dialog": {
        "extra": {
            "enable_volc_websearch": True,
            "volc_websearch_type": "web_agent",  # web / web_agent
            "volc_websearch_api_key": "your-key",
            "volc_websearch_result_count": 5
        }
    }
}
```

### 4. 唱歌能力（O2.0）

```python
payload = {
    "dialog": {
        "extra": {
            "enable_music": True  # 开启唱歌能力
        }
    }
}
```

## 📐 音频格式

### 输入音频

| 参数 | 值 |
|------|-----|
| 格式 | PCM |
| 声道 | 1（单声道） |
| 采样率 | 16000 Hz |
| 位深 | 16 bit (int16) |
| 字节序 | 小端序 |
| **每包大小** | **640 字节 (20ms)** |

```python
CHUNK = 640  # 16000 * 0.02 * 2
```

### 输出音频

**默认：** OGG 封装的 Opus 音频

**可选 PCM 格式：**

```python
payload = {
    "tts": {
        "audio_config": {
            "format": "pcm_s16le",  # 16bit PCM
            "sample_rate": 24000,
            "channel": 1
        }
    }
}
```

## ⚠️ 注意事项

1. **会话时长限制**：单次会话建议不超过 30 分钟
2. **限流**：默认 60 QPM，10000 TPM
3. **静音保活**：使用 `input_mod: "keep_alive"` 避免超时断开
4. **协议**：必须使用二进制协议，不能使用 JSON
5. **音频包大小**：推荐 20ms (640 字节)

## 🔗 相关资源

- [官方文档](https://www.volcengine.com/docs/6561/100017)
- [火山引擎控制台](https://console.volcengine.com/speech/service)
- [深度技术分析](DEEP_ANALYSIS.md)

## 📄 许可证

MIT License

---

**快速链接：** [返回主文档](../../README.md) | [深度分析](DEEP_ANALYSIS.md)

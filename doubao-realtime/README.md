# 豆包端到端实时语音大模型方案

> 字节跳动豆包语音 Realtime API - 端到端语音对话解决方案

![Python](https://img.shields.io/badge/Python-3.10+-blue)
![License](https://img.shields.io/badge/License-MIT-green)

## 📖 项目简介

豆包端到端实时语音大模型是字节跳动推出的**端到端语音对话解决方案**。与传统的 ASR + LLM + TTS 级联方案不同，豆包采用端到端神经网络模型，直接从音频到音频，大幅降低延迟并提升自然度。

### 核心优势

| 优势 | 说明 |
|------|------|
| **端到端架构** | Audio → Latent Space → Audio，减少中间环节损耗 |
| **超低延迟** | 300-500ms 端到端响应，比传统方案低 60%+ |
| **声音复刻** | 支持 21 个官方克隆音色 + 自定义音色 |
| **角色扮演** | SC2.0 版本高质量角色演绎 |
| **唱歌能力** | O2.0 版本支持唱歌 |
| **外部 RAG** | 支持知识库注入，O 版本独有 |
| **上下文管理** | 完整的 CRUD 操作，最近 20 轮记忆 |

## ✨ 主要特性

### 1. 多版本支持

| 版本 | 音色 | 特点 | 适用场景 |
|------|------|------|----------|
| **O** | 4 个精品音色 | 基础版本 | 通用语音助手 |
| **O2.0** | 4 个精品音色 | 唱歌能力增强 | 音乐陪伴、娱乐 |
| **SC** | 21 个克隆音色 | 声音复刻 1.0 | 定制化对话 |
| **SC2.0** | 克隆音色 2.0 | 角色演绎提升 | 高质量角色扮演 |

### 2. 独有能力

| 能力 | 说明 | 支持版本 |
|------|------|----------|
| **声音复刻** | 上传音频样本，克隆专属音色 | SC / SC2.0 |
| **角色扮演** | 扮演特定角色，支持动作表情描述 | SC / SC2.0 |
| **唱歌** | 检索曲库，演唱歌曲 | O2.0 |
| **外部 RAG** | 注入知识库检索结果 | O |
| **联网搜索** | 内置搜索 + 外部搜索 API | 全部 |
| **上下文 CRUD** | 精细化对话历史管理 | 全部 |
| **打断功能** | ASRInfo 首字检测，实时打断 | 全部 |

### 3. 精品音色（O/O2.0）

```
zh_female_vv_jupiter_bigtts         → vv（活泼灵动女声）
zh_female_xiaohe_jupiter_bigtts     → xiaohe（甜美活泼，台湾口音）
zh_male_yunzhou_jupiter_bigtts      → yunzhou（清爽沉稳男声）
zh_male_xiaotian_jupiter_bigtts     → xiaotian（清爽磁性男声）
```

### 4. 克隆音色（SC）

```
ICL_zh_female_aojiaonvyou_tob       → 傲娇女友
ICL_zh_female_bingjiaojiejie_tob    → 冰系姐姐
ICL_zh_male_chengshuzongcai_tob     → 成熟总裁
...共21个官方克隆音色
```

## 🚀 快速开始

### 1. 安装依赖

```bash
cd doubao-realtime/DIY

pip install websocket-client pyaudio python-dotenv
```

### 2. 配置 API Key

```bash
# 从火山引擎控制台获取
cp .env.example .env

# 编辑 .env 文件
DOUBAO_APP_ID=your-app-id
DOUBAO_ACCESS_KEY=your-access-key
```

**获取配置：** [火山引擎控制台](https://console.volcengine.com/speech/service)

### 3. 运行示例

```bash
python doubao_diy.py
```

## 📁 项目结构

```
doubao-realtime/
├── DIY/                            # DIY 示例
│   ├── doubao_diy.py              # 主程序（完整实现）
│   ├── README.md                  # 详细使用指南
│   ├── DEEP_ANALYSIS.md           # 深度技术分析
│   └── .env.example               # 环境变量模板
└── README.md                       # 本文件
```

## 🎯 技术亮点

### 二进制协议

豆包 Realtime API 使用**自定义二进制协议**，而非 JSON：

```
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
```

**优势：**
- 传输效率比 JSON 高 30-50%
- 无需 JSON 解析，直接字节操作
- 音频数据无需 Base64 编码

### 打断机制

```python
def handle_event(data):
    if event_id == 450:  # ASRInfo - 检测到用户开始说话
        player.stop_playing()  # 立即停止播放
```

**原理：**
- 服务端检测到用户说话的首字
- 立即返回 ASRInfo 事件
- 客户端收到后停止当前播放
- 实现流畅的打断体验

### 上下文管理

```python
# 添加上下文
ConversationCreate (510)

# 查询上下文（最近20轮）
ConversationRetrieve (512)

# 更新上下文
ConversationUpdate (511)

# 删除上下文
ConversationDelete (514)
```

## 📊 与其他方案对比

### 功能对比

| 功能 | 豆包 | 阿里云 Qwen-Omni | 智谱 GLM |
|------|------|-----------------|----------|
| **端到端架构** | ✅ | ✅ | ✅ |
| **声音复刻** | ✅ | ❌ | ❌ |
| **角色扮演** | ✅ | ❌ | ❌ |
| **唱歌** | ✅ | ❌ | ❌ |
| **Function Call** | ❌ | ❌ | ✅ |
| **联网搜索** | ✅ | ✅ | ✅ |
| **外部 RAG** | ✅ | ❌ | ❌ |
| **上下文管理** | ✅ CRUD | ❌ | ❌ |
| **协议** | 二进制 | JSON | JSON |

### 技术对比

| 维度 | 豆包 | Qwen-Omni | GLM |
|------|------|-----------|-----|
| **协议效率** | ⭐⭐⭐⭐⭐ 二进制 | ⭐⭐⭐ JSON | ⭐⭐⭐ JSON |
| **延迟** | ⭐⭐⭐⭐⭐ 300-500ms | ⭐⭐⭐⭐ ~500ms | ⭐⭐⭐⭐ ~500ms |
| **音色数量** | ⭐⭐⭐⭐ 4+21 | ⭐⭐⭐⭐⭐ 49 | ⭐⭐⭐ 多种 |
| **定制能力** | ⭐⭐⭐⭐⭐ 声音复刻 | ⭐⭐ | ⭐⭐⭐ |
| **集成难度** | ⭐⭐ 二进制协议 | ⭐⭐⭐⭐ SDK | ⭐⭐⭐⭐ SDK |

## 🎚️ 音频格式

### 输入音频

| 参数 | 值 |
|------|-----|
| 格式 | PCM |
| 声道 | 1（单声道） |
| 采样率 | 16000 Hz |
| 位深 | 16 bit (int16) |
| 字节序 | 小端序 |
| **每包大小** | **640 字节 (20ms)** |

### 输出音频

| 格式 | 说明 |
|------|------|
| **默认** | OGG 封装的 Opus 音频 |
| **可选** | PCM (16bit 或 32bit, 24kHz) |

## ⚠️ 注意事项

1. **会话时长限制**：单次会话建议不超过 30 分钟
2. **限流**：默认 60 QPM（每分钟 StartSession 事件数），10000 TPM
3. **静音保活**：使用 `input_mod: "keep_alive"` 避免超时断开
4. **协议**：必须使用二进制协议
5. **音频包**：推荐 20ms (640 字节)，发送后休眠 20ms

## 🔧 配置示例

### 基础配置（O 版本）

```python
{
    "dialog": {
        "bot_name": "豆包",
        "system_role": "你是一个友好、专业的AI助手。",
        "speaking_style": "亲切自然",
        "extra": {
            "model": "O"
        }
    }
}
```

### 角色扮演配置（SC2.0 版本）

```python
{
    "dialog": {
        "character_manifest": "你是傲娇女友，说话有点拽但内心温柔。",
        "extra": {
            "model": "2.2.0.0"  # SC2.0
        }
    }
}
```

### 唱歌配置（O2.0 版本）

```python
{
    "dialog": {
        "extra": {
            "model": "1.2.1.0",  # O2.0
            "enable_music": True
        }
    }
}
```

### 联网搜索配置

```python
{
    "dialog": {
        "extra": {
            "enable_volc_websearch": True,
            "volc_websearch_type": "web_agent",
            "volc_websearch_api_key": "your-key"
        }
    }
}
```

## 📚 适用场景

| 场景 | 推荐版本 | 核心能力 |
|------|----------|----------|
| **虚拟女友/男友** | SC2.0 | 角色扮演+声音复刻 |
| **音乐陪伴** | O2.0 | 唱歌能力 |
| **企业知识库** | O | 外部 RAG |
| **游戏 NPC** | SC/SC2.0 | 角色演绎 |
| **通用助手** | O | 稳定可靠 |
| **定制客服** | SC | 声音复刻 |

## 🔗 相关资源

- [官方文档](https://www.volcengine.com/docs/6561/100017)
- [火山引擎控制台](https://console.volcengine.com/speech/service)
- [DIY 示例](DIY/README.md)
- [深度技术分析](DIY/DEEP_ANALYSIS.md)

## 📄 许可证

MIT License

---

**快速链接：** [返回主文档](../README.md) | [DIY 示例](DIY/README.md) | [深度分析](DIY/DEEP_ANALYSIS.md)

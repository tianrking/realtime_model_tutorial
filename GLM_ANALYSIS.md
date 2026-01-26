# GLM-Realtime API 详细分析文档

## 一、产品概述

GLM-Realtime API 是智谱 AI 提供的实时音视频通话 API，具有以下核心能力：

### 1.1 核心功能

| 功能 | 说明 |
|------|------|
| **实时音视频交互** | 支持文本、音频、视频多模态输入，输出文本和音频 |
| **对话打断** | 用户可随时打断 AI 的回复，通过 `response.cancel` 消息控制 |
| **VAD 检测** | 支持服务端 VAD（自动检测说话结束）和客户端 VAD（手动控制） |
| **内置搜索** | audio 模式下可开启自动搜索，video 模式下模型自动补充搜索内容 |
| **历史会话** | 所有会话历史保存在一次 WebSocket 连接中 |
| **Function Calling** | 支持工具调用，可扩展自定义功能 |

### 1.2 支持的模型

| 模型编码 | 说明 |
|---------|------|
| `glm-realtime-flash` | 快速响应模型 |
| `glm-realtime-air` | 高质量模型 |

### 1.3 产品定价

- **限时免费**

---

## 二、接口基础

### 2.1 连接地址

```
wss://open.bigmodel.cn/api/paas/v4/realtime
```

### 2.2 传输协议

- **协议**: WebSocket（全双工通讯）
- **消息格式**: 文本格式（JSON）或二进制格式
- **持久连接**: 建立 TCP 连接后可持续双向传输数据

### 2.3 鉴权方式

#### 方式一：客户端鉴权（JWT）

适用于前端直接连接的场景，保护 API Key 安全。

**流程**:
```
客户端 -> 服务端: 请求 JWT
服务端 -> 客户端: 返回 JWT（使用 API Key 生成）
客户端 -> GLM API: 使用 JWT 建立 WebSocket 连接
```

**JWT Payload 结构**:
```json
{
  "api_key": "用户标识 id",
  "exp": "过期时间戳（毫秒）",
  "timestamp": "当前时间戳（毫秒）"
}
```

**JWT Header**:
```json
{
  "alg": "HS256",
  "sign_type": "SIGN"
}
```

#### 方式二：服务端鉴权（API Key）

适用于后端调用场景。

**HTTP Header**:
```
Authorization: Bearer {YOUR_API_KEY}
```

**API Key 格式**: `{id}.{secret}`

---

## 三、VAD（声音活动检测）模式对比

### 3.1 Server VAD 模式（推荐）

| 特性 | 说明 |
|------|------|
| **客户端复杂度** | 低，仅需持续上传音频 |
| **打断控制** | 由 Realtime Server 完全托管 |
| **说话检测** | 由服务端自动判断 |
| **触发机制** | 服务端自动创建响应 |

**适用场景**: 简单的语音对话应用，不需要精细控制打断时机

### 3.2 Client VAD 模式

| 特性 | 说明 |
|------|------|
| **客户端复杂度** | 高，需要判断上传时机和触发模型时机 |
| **打断控制** | 由客户端自行决定 |
| **说话检测** | 由客户端自行判断 |
| **触发机制** | 客户端发送 `response.create` 事件触发推理 |

**适用场景**: 需要精确控制对话流程的应用

### 3.3 切换模式

通过 `session.update` 事件中的 `turn_detection.type` 参数控制：
- `"server_vad"`: 服务端 VAD
- `"client_vad"`: 客户端 VAD

---

## 四、数据结构

### 4.1 RealtimeConversationItem（对话项）

用途：定义对话中的项，可以是消息、函数调用或函数调用响应。

```typescript
{
  id?: string;              // 项的唯一 ID，可由客户端生成
  type: string;             // 项类型: message | function_call | function_call_output
  object: string;           // 固定为 "realtime.item"
  status?: string;          // 状态: completed | incomplete
  role?: string;            // 角色: user | assistant | system（仅 message 类型）
  content?: Array<{         // 消息内容数组
    type: string;           // 内容类型: input_audio | text | ...
  }>;
  name?: string;            // 函数调用名称（function_call 类型）
  arguments?: string;       // 函数调用参数（function_call 类型）
  output?: string;          // 函数调用输出（function_call_output 类型）
}
```

### 4.2 RealtimeResponse（响应对象）

用途：定义服务器返回的响应对象结构。

```typescript
{
  id: string;               // 响应的唯一 ID
  object: string;           // 固定为 "realtime.response"
  status: string;           // 状态: completed | cancelled | failed | incomplete
  usage?: {                 // 使用统计（计费信息）
    total_tokens: number;
    input_tokens: number;
    output_tokens: number;
    input_token_details?: {
      cached_tokens?: number;
      text_tokens?: number;
      audio_tokens?: number;
    };
    output_token_details?: {
      text_tokens?: number;
      audio_tokens?: number;
    };
  };
}
```

---

## 五、会话配置（session.update）

### 5.1 基础参数

| 参数名 | 类型 | 必填 | 说明 |
|--------|------|------|------|
| `model` | string | 否 | 模型编码: `glm-realtime-flash` 或 `glm-realtime-air` |
| `input_audio_format` | string | 是 | 输入格式: `wav` 或 `pcm`（可指定采样率如 `pcm16`） |
| `output_audio_format` | string | 是 | 输出格式: 当前仅支持 `pcm`（24kHz, 单声道, 16位） |
| `instructions` | string | 否 | 系统指令，引导模型响应风格 |
| `voice` | string | 否 | 语音选择（见下表） |
| `temperature` | float64 | 否 | 温度参数，范围 [0.0, 1.0]，默认 0.8 |

### 5.2 语音选项（voice）

| 语音代码 | 描述 |
|---------|------|
| `tongtong` | 女声（默认） |
| `female-tianmei` | 甜美女性 |
| `male-qn-daxuesheng` | 青年大学生 |
| `male-qn-jingying` | 精英青年 |
| `lovely_girl` | 萌萌女童 |
| `female-shaonv` | 少女 |

### 5.3 降噪配置（input_audio_noise_reduction）

```json
{
  "input_audio_noise_reduction": {
    "type": "near_field"  // 或 "far_field"
  }
}
```

| 类型 | 适用场景 |
|------|---------|
| `near_field` | 近距离说话，如耳机麦克风 |
| `far_field` | 远距离麦克风，如笔记本或会议室麦克风 |

### 5.4 VAD 配置（turn_detection）

```json
{
  "turn_detection": {
    "type": "server_vad"  // 或 "client_vad"
  }
}
```

### 5.5 Beta 字段配置

```json
{
  "beta_fields": {
    "chat_mode": "audio",           // 必填: audio（音频） | video_passive（视频）
    "tts_source": "e2e",            // 文本转语音方式（已不支持修改）
    "auto_search": true,            // audio 模式下是否开启自动搜索
    "greeting_config": {            // 可选：开场白配置
      "enable": true,
      "content": "你好，我是 AI 助手"
    }
  }
}
```

### 5.6 模态配置（modalities）

| 配置 | 说明 |
|------|------|
| `["text", "audio"]` | 输出文本和音频（默认） |
| `["text"]` | 只输出文本 |

### 5.7 工具配置（tools）

仅在 audio 模式下支持：

```json
{
  "tools": [
    {
      "type": "function",
      "name": "search_engine",
      "description": "基于给定的查询执行通用搜索",
      "parameters": {
        "type": "object",
        "properties": {
          "q": {
            "type": "string",
            "description": "搜索查询"
          }
        },
        "required": ["q"]
      }
    }
  ]
}
```

### 5.8 模式切换注意事项

切换 `chat_mode` 时的历史处理策略：

| 切换方向 | 历史处理 |
|---------|---------|
| video → audio | 对话历史被丢弃 |
| audio → video | 对话历史保留 |

---

## 六、客户端事件

### 6.1 事件列表概览

| 事件类型 | 说明 |
|---------|------|
| `session.update` | 会话配置 |
| `input_audio_buffer.append` | 上传音频 |
| `input_audio_buffer.append_video_frame` | 上传视频帧 |
| `input_audio_buffer.clear` | 清除音频缓冲区 |
| `input_audio_buffer.commit` | 提交音频（Client VAD 需要） |
| `conversation.item.create` | 填充会话信息（文本输入/函数结果） |
| `conversation.item.delete` | 删除会话历史项 |
| `conversation.item.retrieve` | 查询会话历史项 |
| `response.create` | 创建模型回复（Client VAD 需要） |
| `response.cancel` | 取消模型调用 |

### 6.2 上传音频（input_audio_buffer.append）

**说明**: 将音频数据上传至缓冲区

**参数**:
```json
{
  "type": "input_audio_buffer.append",
  "audio": "<base64 编码的 wav/pcm 音频>",
  "client_timestamp": 1731999464667
}
```

**注意事项**:
- Server VAD: 模型自动检测并提交，无需手动 `commit`
- Client VAD: 需要手动 `commit`
- 最高速率: 50 QPS
- 推荐切分: 100ms 一帧，每秒 10 帧
- 单次最长: 30 秒

### 6.3 上传视频帧（input_audio_buffer.append_video_frame）

**说明**: 视频通话模式下上传视频帧

**参数**:
```json
{
  "type": "input_audio_buffer.append_video_frame",
  "video_frame": "<base64 编码的 .jpg 图片>",
  "client_timestamp": 1731999464667
}
```

**注意事项**:
- 至少需要 2 帧图片进行感知
- 推荐速率: 2 FPS（每秒 2 帧）
- 发送过快可能导致积压

### 6.4 提交音频（input_audio_buffer.commit）

**说明**: 提交已上传的音频/视频，触发模型推理

**参数**:
```json
{
  "type": "input_audio_buffer.commit",
  "client_timestamp": 1732000439437
}
```

**注意事项**:
- 前置条件: 必须先 `append` 有效音频或视频
- Server VAD: 不需要发送此事件
- 视频模式: 如果缓冲区有 `video_frame`，会一起打包提交

### 6.5 创建模型回复（response.create）

**说明**: 触发模型推理

**参数**:
```json
{
  "type": "response.create"
}
```

**注意事项**:
- Server VAD: 服务端自动创建
- Client VAD: 需手动发送
- video 模式: 前置条件是至少上传一张图片

### 6.6 取消模型调用（response.cancel）

**说明**: 取消正在进行的响应

**参数**:
```json
{
  "type": "response.cancel",
  "client_timestamp": 1732000444494
}
```

### 6.7 填充会话信息（conversation.item.create）

**说明**: 向对话上下文添加内容，用于上传函数调用结果

**参数**:
```json
{
  "event_id": "evt_fakeId",
  "type": "conversation.item.create",
  "item": {
    "type": "function_call_output",
    "output": "{\"result\": \"搜索结果...\"}"
  }
}
```

---

## 七、服务端事件

### 7.1 事件分类

| 类别 | 事件 |
|------|------|
| **会话管理** | `session.updated`, `conversation.created` |
| **音频缓冲** | `input_audio_buffer.committed`, `input_audio_buffer.cleared` |
| **VAD 检测** | `input_audio_buffer.speech_started`, `input_audio_buffer.speech_stopped` |
| **响应生命周期** | `response.created`, `response.done`, `response.cancelled` |
| **文本输出** | `response.text.delta`, `response.text.done` |
| **音频输出** | `response.audio.delta`, `response.audio.done` |
| **音频转录** | `response.audio_transcript.delta`, `response.audio_transcript.done` |
| **输入转录** | `conversation.item.input_audio_transcription.completed/failed` |
| **函数调用** | `response.function_call_arguments.done`, `response.function_call.simple_browser` |
| **输出项** | `response.output_item.added/done`, `response.content_part.added/done` |
| **系统** | `error`, `heartbeat` |

### 7.2 会话事件

#### session.updated

会话创建/更新后立即返回

```json
{
  "event_id": "",
  "type": "session.updated",
  "session": {
    "model": "glm-realtime-flash",
    "input_audio_format": "wav",
    "output_audio_format": "pcm",
    ...
  }
}
```

#### conversation.created

创建会话后返回，每个会话创建一个对话

```json
{
  "type": "conversation.created",
  "conversation": {
    "id": "<id>",
    "object": "realtime.conversation"
  }
}
```

### 7.3 VAD 检测事件（Server VAD 专用）

#### input_audio_buffer.speech_started

检测到语音开始

```json
{
  "event_id": "event7e2c218d1f8a4f01bbdc857922e6fe86",
  "type": "input_audio_buffer.speech_started"
}
```

#### input_audio_buffer.speech_stopped

检测到语音结束，同时会发送 `conversation.item.created` 事件

```json
{
  "event_id": "evente5587f654b294efd964dd03d8653d65b",
  "type": "input_audio_buffer.speech_stopped"
}
```

### 7.4 文本输出事件

#### response.text.delta

流式返回模型生成的文本

```json
{
  "event_id": "event2dfd64945afc446b8626c131d3b92556",
  "type": "response.text.delta",
  "response_id": "resp3840c7f9227f411b95ec55902b5363d6",
  "delta": "观众",
  "item_id": "itemxxxxxxx"
}
```

#### response.text.done

文本输出完成（被打断时不会返回）

```json
{
  "type": "response.text.done",
  "response_id": "<response_id>",
  "item_id": "<item_id>",
  "transcript": "<完整文本>"
}
```

### 7.5 音频输出事件

#### response.audio.delta

流式返回 PCM 音频（24kHz, 单声道, 16位, base64 编码）

```json
{
  "type": "response.audio.delta",
  "response_id": "respbc50304acdea479b8bd55efd5346dbdf",
  "delta": "<base64 encoded pcm audio>",
  "item_id": "itemxxxxxxx"
}
```

#### response.audio.done

音频输出完成

```json
{
  "type": "response.audio.done",
  "response_id": "<response_id>",
  "item_id": "<item_id>"
}
```

### 7.6 音频转录事件

#### response.audio_transcript.delta

流式返回 AI 语音对应的文本

```json
{
  "type": "response.audio_transcript.delta",
  "response_id": "resp3840c7f9227f411b95ec55902b5363d6",
  "delta": "观众",
  "item_id": "itemxxxxxxx"
}
```

#### response.audio_transcript.done

音频转录完成

```json
{
  "type": "response.audio_transcript.done",
  "response_id": "<response_id>",
  "item_id": "<item_id>",
  "transcript": "<完整转录文本>"
}
```

### 7.7 输入音频转录事件

#### conversation.item.input_audio_transcription.completed

用户语音转文本完成

```json
{
  "type": "conversation.item.input_audio_transcription.completed",
  "event_id": "event_ASFKtkZnkS1B5zU49KPP8",
  "item_id": "item_ASFKsCEx8iuucKeuJOBvX",
  "transcript": "给我讲个冷笑话"
}
```

### 7.8 函数调用事件

#### response.function_call_arguments.done

模型发起函数调用

```json
{
  "type": "response.function_call_arguments.done",
  "response_id": "resp15b6021ce20c4d1094fffc0ec3e183c4",
  "name": "phoneCall",
  "arguments": "{\"name\": \"张三\"}"
}
```

**注意**: 可能会返回多次此事件（如"查北京、上海天气"会调用两次）

#### response.function_call.simple_browser

video 模式触发内置搜索

```json
{
  "type": "response.function_call.simple_browser",
  "name": "simple_brower",
  "session": {
    "beta_fields": {
      "simple_brower": {
        "description": "我帮你查查"  // 搜索前的拖延话术
      }
    }
  }
}
```

### 7.9 响应生命周期事件

#### response.created

开始创建响应

```json
{
  "type": "response.created",
  "response": {
    "id": "respee64945eafb44facac88cea6f9de86f5",
    "status": "in_progress",
    "usage": { ... }
  }
}
```

#### response.done

响应完成，包含最终状态和 token 统计

```json
{
  "type": "response.done",
  "response": {
    "id": "respee64945eafb44facac88cea6f9de86f5",
    "status": "completed",
    "usage": {
      "total_tokens": 100,
      "input_tokens": 50,
      "output_tokens": 50,
      ...
    }
  }
}
```

#### response.cancelled

响应被取消

```json
{
  "type": "response.cancelled",
  "response": {
    "id": "respee64945eafb44facac88cea6f9de86f5",
    "status": "cancelled"
  }
}
```

### 7.10 错误事件

#### error

发生错误时返回

```json
{
  "type": "error",
  "error": {
    "type": "invalid_request_error",
    "code": "invalid_event",
    "message": "The 'type' field is missing."
  }
}
```

### 7.11 心跳事件

#### heartbeat

每 30 秒返回一次，表示连接活跃

```json
{
  "type": "heartbeat"
}
```

---

## 八、完整交互流程

### 8.1 Server VAD + Audio 模式

```
客户端                              服务器
   |                                   |
   |----------- WebSocket 连接 ------->|
   |                                   |
   |<------ session.updated ------------|
   |<------ conversation.created -------|
   |                                   |
   |--- [持续上传音频] --------------->|
   |    input_audio_buffer.append      |
   |                                   |
   |<------ speech_started -------------|
   |                                   |
   |--- [持续上传音频] --------------->|
   |                                   |
   |<------ speech_stopped -------------|
   |<------ input_audio_buffer.committed|
   |                                   |
   |<------ response.created -----------|
   |<------ audio_transcript.delta -----|
   |<------ audio.delta -----------------|
   |                                   |
   |<------ response.done --------------|
```

### 8.2 Client VAD + Video 模式

```
客户端                              服务器
   |                                   |
   |----------- WebSocket 连接 ------->|
   |----------- session.update ------->|
   |                                   |
   |--- [上传视频帧 2FPS] ----------->|
   |    append_video_frame             |
   |                                   |
   |--- [上传音频] ------------------->|
   |    input_audio_buffer.append      |
   |                                   |
   |----------- commit ---------------->|
   |----------- response.create ------->|
   |                                   |
   |<------ response.created -----------|
   |<------ function_call.simple_browser (如需搜索)
   |<------ audio_transcript.delta -----|
   |<------ audio.delta -----------------|
   |                                   |
   |<------ response.done --------------|
```

### 8.3 带函数调用的流程

```
客户端                              服务器
   |                                   |
   |--- [用户提问需要搜索] ----------->|
   |                                   |
   |<------ response.created -----------|
   |<------ function_call_arguments.done
   |    (name: "search_engine")        |
   |                                   |
   |--- [执行搜索，获取结果] ----------|
   |                                   |
   |--- conversation.item.create ----->|
   |    (上传搜索结果)                 |
   |                                   |
   |<------ response.created -----------|
   |<------ audio_transcript.delta -----|
   |<------ audio.delta -----------------|
   |                                   |
   |<------ response.done --------------|
```

---

## 九、可以做什么

基于以上分析，GLM-Realtime API 可以实现以下应用场景：

### 9.1 实时语音助手
- 智能客服
- 语音秘书
- 语音笔记助手

### 9.2 教育应用
- 口语练习伙伴
- 语言学习助手
- 知识问答老师

### 9.3 视频交互应用
- 视频客服
- 视频面试助手
- 手势识别交互

### 9.4 特殊功能
- 实时打断对话
- Function Calling 扩展能力
- 内置搜索增强
- 多轮对话记忆

### 9.5 开发资源

| 资源 | 说明 |
|------|------|
| Python SDK | [官方文档链接] |
| 前端开源代码 | [GitHub 仓库] |
| 模型速率限制 | 查看文档 |
| API Key 管理 | [开放平台](https://open.bigmodel.cn/apikeys) |

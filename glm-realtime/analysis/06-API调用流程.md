# 06 - API 调用流程

## 完整交互流程图

### Server VAD + Audio 模式（推荐）

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                              客户端                                          │
│                                                                              │
│  ┌─────────────┐     ┌─────────────┐     ┌─────────────┐                   │
│  │  音频录制    │ ──→ │  分帧处理    │ ──→ │  Base64编码  │                   │
│  └─────────────┘     └─────────────┘     └─────────────┘                   │
│                                                           │                 │
│                                                           ▼                 │
│  ┌─────────────────────────────────────────────────────────────────────┐   │
│  │                    WebSocket 连接                                    │   │
│  │  wss://open.bigmodel.cn/api/paas/v4/realtime                         │   │
│  │  Authorization: Bearer {API_KEY}                                      │   │
│  └─────────────────────────────────────────────────────────────────────┘   │
│                                                                              │
└─────────────────────────────────────────────────────────────────────────────┘
                                    │
                                    │ ① WebSocket 连接
                                    ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│                              服务端                                          │
│                                                                              │
│  ① session.created              ┌──────────────────────────────────────┐  │
│  ② session.updated              │  实时音频处理引擎                      │  │
│  ③ conversation.created         │  - VAD 检测                           │  │
│                                    │ - 语音识别 (ASR)                     │  │
│                                    │ - 模型推理 (GLM)                     │  │
│                                    │ - 语音合成 (TTS)                     │  │
│                                    └──────────────────────────────────────┘  │
│                                                                              │
└─────────────────────────────────────────────────────────────────────────────┘
```

### 详细消息时序

```
客户端                            服务端
  │                                │
  │──────── WebSocket 连接 ────────→│
  │                                │
  │←──────── session.created ───────│
  │←──────── session.updated ───────│
  │←──────── conversation.created ──│
  │                                │
  │════════ 开始发送音频流 ══════════│
  │──────── input_audio_buffer.append (帧1) ────→│
  │──────── input_audio_buffer.append (帧2) ────→│
  │──────── input_audio_buffer.append (帧3) ────→│
  │           ...                   │
  │                                │
  │←────── input_audio_buffer.speech_started ────│ (检测到语音)
  │           ...                   │
  │──────── input_audio_buffer.append (帧N) ────→│
  │           ...                   │
  │                                │
  │←────── input_audio_buffer.speech_stopped ────│ (语音结束)
  │←────── input_audio_buffer.committed ──────────│
  │←────── conversation.item.created ─────────────│
  │                                │
  │══════════ AI 开始回复 ════════════════════════│
  │                                │
  │←────── response.created ─────────────────────│
  │←────── response.audio_transcript.delta (你) ─│
  │←────── response.audio.delta (PCM数据) ───────│
  │←────── response.audio_transcript.delta (好) ─│
  │←────── response.audio.delta ─────────────────│
  │           ...                   │
  │←────── response.audio_transcript.done ───────│
  │←────── response.audio.done ──────────────────│
  │←────── response.done ────────────────────────│
  │                                │
```

---

## Client VAD 模式流程

```
客户端                            服务端
  │                                │
  │════════ 发送音频流 ═════════════│
  │──────── input_audio_buffer.append (帧1) ────→│
  │──────── input_audio_buffer.append (帧2) ────→│
  │           ...                   │
  │                                │
  │════════ 主动提交音频 ════════════│
  │──────── input_audio_buffer.commit ─────────→│
  │                                │
  │════════ 触发模型推理 ════════════│
  │──────── response.create ─────────────────→│
  │                                │
  │══════════ AI 回复 ═══════════════│
  │←────── response.created ─────────────────────│
  │←────── response.audio.delta ─────────────────│
  │           ...                   │
  │←────── response.done ────────────────────────│
```

---

## 函数调用流程

```
客户端                            服务端
  │                                │
  │════════ 用户说话 ═══════════════│
  │──────── input_audio_buffer.append ─────────→│
  │                                │
  │←────── speech_started / stopped ────────────│
  │←────── committed ───────────────────────────│
  │                                │
  │════════ 模型识别需要函数调用 ════│
  │←────── response.created ─────────────────────│
  │←────── response.function_call_arguments.done │
  │         name: "phoneCall"                     │
  │         arguments: '{"contact_name": "张三"}'│
  │                                │
  │════════ 客户端执行函数 ══════════│
  │  1. 解析 arguments                │
  │  2. 执行业务逻辑                  │
  │  3. 构造结果                      │
  │                                │
  │════════ 返回函数结果 ═════════════│
  │──────── conversation.item.create ─────────→│
  │         type: "function_call_output"        │
  │         output: '{"status": "success"}'    │
  │                                │
  │════════ 继续对话 ═════════════════│
  │──────── response.create ─────────────────→│
  │                                │
  │════════ 模型继续回复 ════════════│
  │←────── response.created ─────────────────────│
  │←────── response.audio.delta ─────────────────│
  │←────── response.done ────────────────────────│
```

---

## 视频模式流程

```
客户端                            服务端
  │                                │
  │════════ 持续发送视频帧 ═════════│
  │──────── append_video_frame (帧1) ─────────→│ [2 FPS]
  │           (100ms后)
  │──────── append_video_frame (帧2) ─────────→│
  │           (500ms后)
  │           ...                   │
  │                                │
  │════════ 同时发送音频 ════════════│
  │──────── input_audio_buffer.append ────────→│
  │           ...                   │
  │                                │
  │════════ Server VAD 自动检测 ════│
  │←────── speech_started ──────────────────────│
  │←────── speech_stopped ──────────────────────│
  │←────── committed ───────────────────────────│
  │                                │
  │════════ 模型理解视频内容 ════════│
  │                                │ [模型使用视频帧]
  │←────── response.created ─────────────────────│
  │←────── response.audio.delta ─────────────────│
  │←────── response.done ────────────────────────│
```

---

## 并发发送和接收模式

### 代码结构

```python
async def main():
    async with RTLowLevelClient(...) as client:
        # 创建并发任务
        send_task = asyncio.create_task(send_audio(client))
        receive_task = asyncio.create_task(receive_messages(client))

        # 等待所有任务完成
        await asyncio.gather(send_task, receive_task)
```

### 时序图

```
时间轴 →

┌─────────────────────────────────────────────────────────────┐
│                         主协程                               │
│  async with client:                                          │
│    send_task = create_task(send_audio)                      │
│    receive_task = create_task(receive_messages)             │
│    await gather(send_task, receive_task)                    │
└─────────────────────────────────────────────────────────────┘
           │                              │
           ▼                              ▼
┌──────────────────────┐    ┌──────────────────────────────┐
│    send_audio 协程    │    │   receive_messages 协程      │
│                      │    │                              │
│  ┌────────────────┐  │    │  while not closed:           │
│  │ 读取音频帧      │  │    │    msg = await recv()       │
│  │ Base64 编码     │  │    │    handle_message(msg)      │
│  │ send(append)   │──┼────→│                              │
│  │ sleep(100ms)   │  │    │  ┌────────────────────────┐ │
│  └────────────────┘  │    │  │ 处理各类服务端消息       │ │
│         ↑            │    │  │ - session.updated       │ │
│         └────────────┘  │    │  │ - audio.delta          │ │
│       循环发送         │    │  │ - function_call        │ │
└──────────────────────┘    │  │ - ...                  │ │
                           │  └────────────────────────┘ │
                           └──────────────────────────────┘
```

---

## 消息发送速率

### 推荐速率

| 消息类型 | 推荐速率 | 说明 |
|---------|---------|------|
| `input_audio_buffer.append` | 10 FPS (100ms/帧) | 平衡实时性和效率 |
| `input_audio_buffer.append_video_frame` | 2 FPS (500ms/帧) | 视频模式，避免积压 |
| `response.create` | 按需发送 | Client VAD 模式 |

### 限流说明

```
API 限制：50 QPS (每秒最多 50 次请求)

音频发送：
- 100ms/帧 = 10 FPS
- 远低于 50 QPS 限制 ✓

视频帧发送：
- 2 FPS = 2 QPS
- 远低于限制 ✓

错误示例：
- 10ms/帧 = 100 FPS
- 超过 50 QPS 限流 ✗
```

---

## 错误处理流程

### 连接错误

```
客户端尝试连接
        │
        ↓
   WebSocket 握手
        │
    ┌───┴───┐
    │       │
   成功    失败
    │       │
    │       ↓
    │   WSServerHandshakeError
    │       │
    │       ↓
    │   ConnectionError
    │   (包含响应头)
    │       │
    └───────┴──→ 退出/重试
```

### 消息处理错误

```
接收消息
    │
    ↓
解析 JSON
    │
┌───┴───┐
│       │
成功    失败
│       │
│       ↓
│   返回原始数据
│   打印警告
│       │
└───────┴──→ 继续接收下一条
```

---

## 心跳机制

```
服务端每 30 秒发送心跳

客户端                            服务端
  │                                │
  │                                │
  │←────────────────── heartbeat ──│ [30 秒]
  │                                │
  │  [忽略/记录日志]               │
  │                                │
  │←────────────────── heartbeat ──│ [30 秒]
  │                                │
  │  [确认连接活跃]                │
  │                                │
```

**用途**:
- 检测连接是否存活
- 防止中间设备断开空闲连接
- 客户端可用来实现超时重连

---

## 会话生命周期

```
┌─────────────────────────────────────────────────────────────────────┐
│                        会话生命周期                                    │
├─────────────────────────────────────────────────────────────────────┤
│                                                                      │
│  ┌─────────┐   connect()    ┌─────────┐   session.update   ┌───────┐│
│  │ 初始状态 │ ──────────────→│ 已连接   │ ─────────────────→│ 配置中 ││
│  └─────────┘                └─────────┘                    └───────┘│
│                                                              │      │
│                                                   session.updated │      │
│                                                              ↓      │
│  ┌─────────┐  conversation.created  ┌─────────┐  持续对话  ┌─────────┐│
│  │ 已就绪   │ ◄────────────────────│ 活跃状态 │◄──────────│ 活跃状态 ││
│  └─────────┘                      └─────────┘           └─────────┘│
│      │                                   │                     │     │
│      │ close()                          │ 错误/关闭           │     │
│      ↓                                  ↓                     ↓     │
│  ┌─────────┐                        ┌─────────┐             ┌─────────┐│
│  │ 已关闭   │                        │ 已关闭   │             │ 已关闭   ││
│  └─────────┘                        └─────────┘             └─────────┘│
│                                                                      │
└─────────────────────────────────────────────────────────────────────┘
```

---

## 完整代码模板

```python
import asyncio
from rtclient import RTLowLevelClient
from rtclient.models import SessionUpdateMessage, SessionUpdateParams, ServerVAD

async def main():
    url = "wss://open.bigmodel.cn/api/paas/v4/realtime"
    headers = {"Authorization": f"Bearer {API_KEY}"}

    async with RTLowLevelClient(url, headers) as client:
        # 1. 配置会话
        await client.send(SessionUpdateMessage(
            session=SessionUpdateParams(
                input_audio_format="wav",
                output_audio_format="pcm",
                modalities={"audio", "text"},
                turn_detection=ServerVAD(),
                beta_fields={"chat_mode": "audio"}
            )
        ))

        # 2. 并发发送和接收
        send_task = asyncio.create_task(send_audio_stream(client))
        receive_task = asyncio.create_task(receive_messages(client))

        await asyncio.gather(send_task, receive_task)

async def send_audio_stream(client):
    """发送音频流"""
    while recording:
        audio_chunk = get_audio_chunk()
        await client.send(InputAudioBufferAppendMessage(
            audio=base64.b64encode(audio_chunk).decode()
        ))
        await asyncio.sleep(0.1)  # 100ms/帧

async def receive_messages(client):
    """接收并处理消息"""
    async for message in client:
        if message.type == "response.audio.delta":
            play_audio(message.delta)
        elif message.type == "response.done":
            print("响应完成")

if __name__ == "__main__":
    asyncio.run(main())
```

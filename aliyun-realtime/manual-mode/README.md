# Manual 模式示例

## 📖 模式简介

**Manual 模式** 是由用户完全控制对话时机的模式，通过按键来控制录音和发送。

### 工作原理

```
┌──────────┐ 按下空格   ┌──────────┐ 松开空格   ┌──────────┐
│   待机   │──────────>│  录音中  │──────────>│  发送中  │
└──────────┘            └──────────┘            └──────────┘
    ▲                                                │
    │                                                ▼
  持续监听                                      AI 开始回复
```

### 与 VAD 模式对比

| 特性 | VAD 模式 | Manual 模式 |
|------|----------|-------------|
| 🎯 触发方式 | 自动检测语音 | 按空格键控制 |
| ⏱️ 响应时机 | 检测到静音后自动 | 用户主动发送 |
| 🎮 用户体验 | 类似打电话 | 类似对讲机 |
| 🔧 适用场景 | 连续对话 | 精确控制 |
| 📊 网络消耗 | 可能发送无用音频 | 只发送需要的音频 |

---

## 🚀 快速开始

### 1. 安装依赖

```bash
# 在项目根目录执行
uv sync --extra all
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
uv run python manual-mode/main.py
```

---

## 🎮 操作说明

### 基本操作

| 按键 | 功能 | 说明 |
|------|------|------|
| `按住空格` | 开始录音 | 🔴 红色指示灯，显示"录音中..." |
| `松开空格` | 发送音频 | ⏹ 提交音频，AI 开始回复 |
| `ESC` | 退出程序 | 清理资源并关闭连接 |

### 操作流程

```
1. 程序启动后进入待机状态
        │
        ▼
2. 按住空格键 → 开始录音 → 🎤 对着麦克风说话
        │
        ▼
3. 松开空格键 → 发送音频 → AI 思考并回复
        │
        ▼
4. 等待 AI 回复完成 → 回到待机状态
        │
        ▼
   循环 2-4 步...
```

---

## ⚙️ 配置说明

### 关键配置差异

Manual 模式与 VAD 模式的唯一关键差异在于：

```python
# VAD 模式：启用服务端语音检测
conv.update_session(
    ...,
    turn_detection={
        'type': 'server_vad',
        'threshold': 0.5,
        'silence_duration_ms': 800
    }
)

# Manual 模式：关闭语音检测，完全手动控制
conv.update_session(
    ...,
    turn_detection=None  # ← 关键差异
)
```

### 完整配置示例

```python
conv.update_session(
    # 输出模态
    output_modalities=[MultiModality.AUDIO, MultiModality.TEXT],

    # 音色选择
    voice='Cherry',

    # 系统提示词
    instructions="你是AI助手，请简洁回答",

    # 输入/输出音频格式
    input_audio_format='pcm16',
    output_audio_format='pcm24',

    # Manual 模式：关闭 VAD
    turn_detection=None
)
```

---

## 📡 事件流程

```
用户操作                      客户端                       服务端
   │                            │                            │
   │  按住空格键                 │                            │
   ├──────────────────────────>│                            │
   │                            │  开始读取音频数据            │
   │                            │  (持续发送 append 事件)      │
   │                            ├──────────────────────────>│
   │  说话中...                 │                            │
   │                            │  audio_buffer.append       │
   │                            ├──────────────────────────>│  (持续)
   │                            │                            │
   │  松开空格键                 │                            │
   ├──────────────────────────>│                            │
   │                            │  发送 commit 事件           │
   │                            ├──────────────────────────>│
   │                            │                            │  处理音频
   │                            │                            │  生成回复
   │                            │<──────────────────────────┤
   │  播放音频                   │  response.audio.delta      │
   │<───────────────────────────┤                            │
   │                            │                            │
   │  显示文本                   │  transcript.done           │
   │<───────────────────────────┤                            │
   │                            │<──────────────────────────┤
   │                            │  response.done             │
   │                            │                            │
```

---

## 💡 使用技巧

### 1. 自定义快捷键

修改 `on_press` 和 `on_release` 方法：

```python
# 使用 Enter 键代替空格键
if key == pynput.keyboard.Key.enter:
    # ... 录音逻辑

# 使用字母键
if hasattr(key, 'char') and key.char == 'r':
    # ... 录音逻辑
```

### 2. 添加视觉反馈

```python
def on_press(self, key):
    if key == pynput.keyboard.Key.space:
        self.is_recording = True
        # 打印进度条动画
        for i in range(10):
            if not self.is_recording:
                break
            print("█" * (i + 1), end='\r', flush=True)
            time.sleep(0.1)
```

### 3. 显示录音时长

```python
def record_audio(self):
    self.start_time = None
    while not self.should_exit:
        if self.is_recording:
            if self.start_time is None:
                self.start_time = time.time()
            duration = time.time() - self.start_time
            print(f"\r🔴 录音中... {duration:.1f}秒", end='', flush=True)
            # ... 读取音频
        else:
            self.start_time = None
```

### 4. 添加音量指示

```python
def get_audio_volume(self, audio_data):
    """计算音频音量（RMS）"""
    import array
    data = array.array('h', audio_data)
    rms = sum(abs(x) for x in data) / len(data)
    return rms

def record_audio(self):
    while not self.should_exit:
        if self.is_recording:
            audio_data = mic.read(3200, exception_on_overflow=False)
            volume = self.get_audio_volume(audio_data)
            # 显示音量条
            bars = int(volume / 100)
            print(f"\r🔴 [{'█' * bars:{20}}] {volume:.0f}", end='', flush=True)
```

---

## 🎯 适用场景

### ✅ 推荐使用 Manual 模式的场景

| 场景 | 原因 |
|------|------|
| 🎙️ **语音备忘录** | 精确控制录制内容 |
| 🎮 **游戏对话** | 玩家主动触发 NPC 对话 |
| 📻 **对讲机应用** | 按住说话，松开发送的经典交互 |
| 🎓 **语音答题** | 用户准备好后开始回答 |
| 🔧 **调试测试** | 完全控制发送时机，便于调试 |

### ❌ 不推荐使用 Manual 模式的场景

| 场景 | 建议使用 |
|------|----------|
| 📞 **连续对话** | VAD 模式（更自然） |
| 👵 **老年用户** | VAD 模式（更简单） |
| 🚗 **免提场景** | VAD 模式（无需按键） |

---

## ⚠️ 常见问题

### Q1: 按空格键没有反应

**A**: 检查以下几点：
1. 确认程序焦点在终端窗口
2. 检查是否被其他程序占用全局快捷键
3. 尝试使用管理员权限运行

### Q2: 录音时断断续续

**A**: 可能原因：
1. CPU 占用过高 - 关闭其他程序
2. 缓冲区大小不合适 - 调整 `frames_per_buffer` 值

### Q3: 如何修改快捷键？

**A**: 参考上面的"自定义快捷键"示例代码。

### Q4: 可以同时支持鼠标控制吗？

**A**: 可以，使用 `pynput.mouse` 监听鼠标事件：

```python
import pynput.mouse

def on_click(x, y, button, pressed):
    if button == pynput.mouse.Button.left:
        if pressed:
            self.is_recording = True
        else:
            self.is_recording = False
            self.conv.commit_audio()

# 在 listener 中添加
with pynput.mouse.Listener(on_click=on_click):
    # ...
```

---

## 🔗 相关链接

- [返回主 README](../README.md)
- [VAD 模式示例](../vad-mode/README.md)
- [WebSocket 原生模式](../websocket-native/README.md)

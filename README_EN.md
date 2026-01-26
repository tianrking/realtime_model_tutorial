# Realtime Model Solutions Collection

> A collection of Realtime voice-to-model implementations and mainstream voice orchestration frameworks for developers.

![Python](https://img.shields.io/badge/Python-3.10+-blue)
![License](https://img.shields.io/badge/License-MIT-green)
![Contributors](https://img.shields.io/badge/Contributors-welcome-orange)

## 📖 Introduction

Realtime models are a new generation of multimodal conversational AI that supports ultra-low latency voice input and output, enabling natural and fluid human-like conversations. This project includes:

### 1. End-to-End Realtime Solutions

Audio → Latent Space → Audio, single path for voice interaction with lowest latency.

| Solution | Provider | Languages | Key Features |
|----------|----------|-----------|---------------|
| **Qwen-Omni-Realtime** | Alibaba Cloud | Chinese, English, 10+ languages | 49 voices, image understanding |
| **GLM-Realtime** | Zhipu AI | Chinese, English | Function Call, video interaction |
| **Doubao Realtime** | ByteDance | Chinese, English | End-to-end, voice cloning, roleplay, singing |
| **StepFun Realtime** | StepFun | Chinese, English, Japanese | Emotion understanding, dialect recognition |
| **OpenAI Realtime** | OpenAI | Multilingual | GPT-4o audio, ultra-low latency |
| **Gemini Live** | Google | Multilingual | Gemini 2.0 Flash, multimodal |
| **Grok Realtime** | xAI | Multilingual | Grok-2 realtime voice, long context |

### 2. Orchestration Solutions (ASR + LLM + TTS)

Speech-to-Text → LLM → Text-to-Speech, flexible module combination, high controllability.

| Framework | Languages | Features | Use Cases |
|----------|-----------|-----------|-----------|
| **[Pipecat](https://github.com/pipecat-ai/pipecat)** | Python/TypeScript | Modular pipeline, multi-service | Rapid prototyping |
| **[LiveKit Agents](https://livekit.io/agents)** | Python/Go/TypeScript | Realtime audio/video, WebRTC | Video conferencing |
| **[TenAgent](https://github.com/TEN-framework/TEN-Agent)** | Python/C++/WASM | Edge computing, high-performance | Edge deployment |

---

## 🎯 Solution Comparison

### Realtime vs Orchestration

| Dimension | End-to-End Realtime | Orchestration (ASR+LLM+TTS) |
|-----------|-------------------|---------------------------|
| **Latency** | Ultra-low (300-500ms) | Low (500-1000ms) |
| **Architecture** | Audio → Latent → Audio | ASR → LLM → TTS |
| **Flexibility** | Fixed model | Freely combine modules |
| **Controllability** | Black-box model | White-box, each step controllable |
| **Cost** | Pay-per-use | Mix different services |
| **Deployment** | Cloud API | Support local/edge deployment |
| **Multimodal** | Partial support | Depends on LLM capabilities |
| **Customization** | Limited | Highly customizable |
| **Maintenance** | No maintenance needed | Maintain each module |
| **Best For** | Quick integration, low latency | Deep customization, on-prem deployment |

### Orchestration Framework Comparison

| Feature | Pipecat | LiveKit Agents | TenAgent |
|---------|---------|----------------|----------|
| **Core** | Voice conversation pipeline | Realtime audio/video platform | High-performance edge AI framework |
| **Languages** | Python, TypeScript | Python, Go, TypeScript | Python, C++, WebAssembly |
| **ASR Support** | OpenAI, Deepgram, Azure, Google | OpenAI, Deepgram, AssemblyAI | Extensible plugins |
| **LLM Support** | OpenAI, Anthropic, Google, Groq | OpenAI, Anthropic, GPT-4 | Extensible plugins |
| **TTS Support** | ElevenLabs, Azure, Google, Cartesia | ElevenLabs, Azure, Google | Extensible plugins |
| **Realtime Video** | ✅ | ✅ (WebRTC native) | ✅ |
| **WebRTC Integration** | Optional | ✅ Native support | Optional |
| **Edge Deployment** | ⚠️ Limited | ❌ Cloud-focused | ✅ Designed for edge |
| **Plugin Ecosystem** | ✅ Rich | ✅ Enterprise-grade | ✅ WASM plugins |
| **Learning Curve** | Medium | Medium | Steep |
| **Use Cases** | Rapid prototyping | Video conferencing | Edge deployment |
| **License** | Apache 2.0 | Commercial+Open Source | Apache 2.0 |

## ✨ Key Features

### General Capabilities

- **Ultra-low latency** - Millisecond response, streaming audio output
- **Multimodal input** - Support voice, image, video and more
- **Natural conversation** - Automatic VAD, interruption and continuation
- **Flexible integration** - Multiple programming language SDKs

### Alibaba Qwen-Omni-Realtime

- 49 high-quality voices (Cherry, Serena, Ethan, etc.)
- Dialect recognition support
- Server-side VAD, minimal client-side processing
- DashScope SDK or native WebSocket protocol

### Zhipu GLM-Realtime

- Native Function Call support
- Multi-language SDK (Python, Golang, TypeScript)
- Frontend React components ready to use
- Complete audio/video processing examples

### Doubao Realtime

- **End-to-end architecture** - Audio → Latent Space → Audio, 300-500ms latency
- **Voice cloning** - SC/SC2.0 versions support cloning (21 official voices)
- **Roleplay** - SC2.0 high-quality character acting
- **Singing** - O2.0 version supports singing
- **External RAG** - Knowledge base injection
- **Context management** - Full CRUD operations
- **Binary protocol** - Efficient transmission, 30-50% bandwidth savings vs JSON

### StepFun Realtime

- **Emotion intelligence** - Recognize emotions in tone
- **Dialect support** - Chinese dialect recognition and simulation
- **Environmental sound understanding** - Understand ambient sounds, background music
- **Multi-language** - Chinese, English, Japanese
- **Native Tool Call** - Built-in web search and knowledge retrieval
- **Voice characteristic understanding** - Infer user age and emotion from voice

> ⚠️ **Note**: StepFun implementation is experimental and may require further testing and optimization.

### OpenAI Realtime

- **GPT-4o audio** - Native audio understanding and generation based on GPT-4o
- **Ultra-low latency** - Millisecond response time
- **Function Call** - Native function calling support
- **WebSocket API** - Realtime bidirectional communication

### Gemini Live

- **Gemini 2.0 Flash** - Google's latest multimodal model
- **Multimodal input** - Realtime audio, video, image processing
- **Streaming response** - Realtime audio output
- **Aurora engine** - High-quality voice synthesis

### Grok Realtime

- **Grok-2 model** - xAI's latest realtime voice model
- **Long context** - Support for extended conversation history
- **Realtime response** - Low-latency audio interaction
- **Twitter integration** - Real-time access to latest information

## 🚀 Quick Start

### Prerequisites

- Python 3.10+
- uv (recommended) or pip
- Microphone and speakers

### Install uv

```bash
# macOS/Linux
curl -LsSf https://astral.sh/uv/install.sh | sh

# Windows
powershell -c "irm https://astral.sh/uv/install.ps1 | iex"
```

### Choose a Solution

#### Option 1: Alibaba Qwen-Omni-Realtime

```bash
cd aliyun-realtime

# Install dependencies
uv sync --extra all

# Configure API Key
echo "DASHSCOPE_API_KEY=sk-xxxxxxxxxxxx" > .env

# Run example
uv run python DIY/diy.py
```

#### Option 2: Zhipu GLM-Realtime

```bash
cd glm-realtime/glm-realtime-sdk/python

# Install dependencies with poetry
poetry install

# Configure API Key
echo "ZHIPUAI_API_KEY=xxxxxxxxxxxx" > .env

# Run example
poetry run python samples/low_level_sample_server_vad.py
```

#### Option 3: Doubao Realtime

```bash
cd doubao-realtime/DIY

# Install dependencies
pip install websocket-client pyaudio python-dotenv

# Configure API Key (get from Volcengine console)
cat > .env << EOF
DOUBAO_APP_ID=your-app-id
DOUBAO_ACCESS_KEY=your-access-key
EOF

# Run example
python doubao_diy.py
```

#### Other Realtime Solutions

##### StepFun Realtime

```bash
cd stepfun-realtime/DIY

# Install dependencies
pip install websocket-client pyaudio python-dotenv

# Configure API Key (get from StepFun platform)
cat > .env << EOF
STEPFUN_API_KEY=your-api-key-here
EOF

# Run example
python stepfun_diy.py
```

##### Other Solutions (Coming Soon)

- **OpenAI Realtime** - [Docs](https://platform.openai.com/docs/api-reference/realtime)
- **Gemini Live** - [Docs](https://ai.google.dev/gemini-2.0-flash)
- **Grok Realtime** - [Docs](https://docs.x.ai/)

### Orchestration Solutions Quick Start

#### Pipecat

```bash
# Install Pipecat
pip install pipecat-ai[daily,deepgram,openai]

# Configure environment
export OPENAI_API_KEY=sk-xxx
export DEEPGRAM_API_KEY=xxx

# Run example
python your_bot.py
```

#### LiveKit Agents

```bash
# Install LiveKit Agents
pip install livekit-agents

# Configure environment
export OPENAI_API_KEY=sk-xxx
export LIVEKIT_URL=wss://your-cluster.livekit.cloud

# Run example
python your_agent.py
```

#### TenAgent

```bash
# Clone repository
git clone https://github.com/TEN-framework/TEN-Agent.git
cd TEN-Agent

# Build (requires CMake and C++ compiler)
mkdir build && cd build
cmake ..
make

# Run
./ten-agent
```

## 📁 Project Structure

```
Realtime_DEMO/
├── README.md                        # This file
├── .gitignore                       # Git ignore config
│
├── aliyun-realtime/                 # Alibaba Qwen-Omni-Realtime
├── glm-realtime/                    # Zhipu GLM-Realtime
├── doubao-realtime/                 # Doubao Realtime
├── stepfun-realtime/                # StepFun Realtime
├── openai-realtime/                 # OpenAI Realtime (coming soon)
├── gemini-live/                     # Gemini Live (coming soon)
└── grok-realtime/                   # Grok Realtime (coming soon)
│
├── pipecat/                         # Pipecat examples (coming soon)
├── livekit-agents/                  # LiveKit Agents examples (coming soon)
└── ten-agent/                       # TenAgent examples (coming soon)
```

## 🎯 Use Cases

| Scenario | Recommended Solution | Reason |
|----------|-------------------|--------|
| **Chinese Voice Assistant** | Qwen-Omni-Realtime | Rich voices, accurate recognition |
| **Need Function Call** | GLM-Realtime / OpenAI | Native support, no extra handling |
| **Virtual Girlfriend/Boyfriend** | Doubao Realtime SC2.0 | Roleplay + voice cloning |
| **Music Companion** | Doubao Realtime O2.0 | Singing ability |
| **Enterprise Knowledge Base** | Doubao Realtime O / Gemini Live / Pipecat | External RAG |
| **English Conversation** | OpenAI Realtime / Gemini Live | GPT-4o / Gemini 2.0 |
| **Twitter Integration** | Grok Realtime | Real-time latest information |
| **Rapid Prototyping** | Qwen-Omni-Realtime / Pipecat | Well-packaged SDK |
| **Web App Integration** | GLM-Realtime / LiveKit Agents | Complete TypeScript SDK |
| **Deep Customization** | Pipecat / TenAgent | Flexible module combination |
| **Multimodal Interaction** | Gemini Live / OpenAI / LiveKit | Video + audio realtime |
| **Video Conference AI** | LiveKit Agents | WebRTC native support |
| **Edge Device Deployment** | TenAgent | Local execution, privacy protection |
| **On-prem Deployment** | Pipecat / TenAgent | High controllability, data stays local |

## 📚 Learning Path

### Beginners

1. Read [aliyun-realtime/DIY/README.md](aliyun-realtime/DIY/README.md)
2. Run DIY example, understand complete event flow
3. Read [LEARNING_SUMMARY.md](aliyun-realtime/DIY/LEARNING_SUMMARY.md) for in-depth understanding

### Advanced Developers

1. Read [FUNCTION_CALL.md](aliyun-realtime/DIY/FUNCTION_CALL.md) for hybrid architecture
2. Reference GLM Realtime's Function Call implementation
3. Choose appropriate solution based on business requirements

### Production Integration

1. Choose appropriate SDK (Python/Golang/TypeScript)
2. Select VAD or Manual mode based on scenario
3. Implement error handling and reconnection
4. Add logging and monitoring

## 🔗 Related Resources

### Official Documentation

#### Realtime Solutions

- [Alibaba Qwen-Omni-Realtime Docs](https://help.aliyun.com/zh/model-studio/developer-reference/realtime-multimodal)
- [Zhipu GLM-Realtime Docs](https://open.bigmodel.cn/dev/api/rtav/GLM-Realtime)
- [Doubao Realtime Docs](https://www.volcengine.com/docs/6561/100017)
- [StepFun Realtime Docs](https://platform.stepfun.com/docs)
- [OpenAI Realtime API Docs](https://platform.openai.com/docs/api-reference/realtime)
- [Gemini Live API Docs](https://ai.google.dev/gemini-2.0-flash)
- [Grok API Docs](https://docs.x.ai/)
- [DashScope SDK](https://github.com/aliyun/dashscope)

#### Orchestration Frameworks

- [Pipecat GitHub](https://github.com/pipecat-ai/pipecat) - Voice conversation orchestration pipeline
- [LiveKit Agents Docs](https://docs.livekit.io/agents) - Realtime audio/video AI agents
- [TenAgent GitHub](https://github.com/TEN-framework/TEN-Agent) - Edge AI framework
- [LiveKit Cloud](https://livekit.io) - Realtime audio/video infrastructure

### Get API Keys

| Platform | URL |
|----------|-----|
| Alibaba DashScope | https://dashscope.console.aliyun.com/apiKey |
| Zhipu AI Platform | https://open.bigmodel.cn/usercenter/apikeys |
| Volcengine | https://console.volcengine.com/speech/service |
| StepFun | https://platform.stepfun.com/ |
| OpenAI | https://platform.openai.com/api-keys |
| Google AI | https://aistudio.google.com/app/apikey |
| xAI | https://console.x.ai/ |
| **Deepgram (ASR)** | https://console.deepgram.com |
| **ElevenLabs (TTS)** | https://elevenlabs.io/app |
| **LiveKit Cloud** | https://cloud.livekit.io |

## ⚠️ Notes

1. **Session duration limit**: Single WebSocket session max 120 minutes
2. **API Key security**: Do not commit API keys to code repository
3. **Audio sample rate**: Input typically 16kHz, output depends on model (16-24kHz)
4. **Network requirements**: Stable network connection, latency < 100ms recommended
5. **Resource usage**: Audio processing requires certain CPU and memory resources

## 🤝 Contributing

Contributions are welcome!

### Adding New Solutions

1. Create new solution folder in root directory
2. Add complete README and example code
3. Update solution list in this README
4. Submit Pull Request

### Solution Requirements

- Complete documentation
- Runnable example code
- Clear project structure
- Necessary comments

## 📄 License

MIT License

---

**Quick Links**: [Aliyun Realtime](aliyun-realtime/) | [GLM Realtime](glm-realtime/) | [Doubao Realtime](doubao-realtime/) | [StepFun Realtime](stepfun-realtime/) | OpenAI Realtime | Gemini Live | Grok Realtime | Pipecat | LiveKit Agents | TenAgent

**Feedback**: Welcome to submit Issues

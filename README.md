# Music Creator

视频理解 + 音乐生成的 AI 工作流。基于视频内容分析，自动生成匹配的情绪背景音乐。

## 功能特性

- **视频分析** — 使用通义千问（Qwen）多模态模型分析视频，提取音乐参数
- **音乐生成** — 基于分析结果，调用 MiniMax Music2.6 生成背景音乐
- **双入口** — 支持 GUI 桌面应用或 FastAPI 服务
- **流式响应** — 视频分析支持 SSE 流式输出
- **音频预览** — 内置音频播放器，支持播放/暂停/下载

## 技术架构

```
┌─────────────┐     ┌─────────────┐     ┌─────────────┐
│   GUI/CLI   │────▶│ Video Agent │────▶│ Music Agent │
│  (Tkinter)  │     │ (DashScope) │     │ (MiniMax)   │
└─────────────┘     └─────────────┘     └─────────────┘
```

### 核心模块

| 模块 | 路径 | 职责 |
|------|------|------|
| `video_agent` | `app/agents/video_agent.py` | 视频 Base64 编码，调用 Qwen 多模态分析 |
| `music_agent` | `app/agents/music_agent.py` | 解析分析结果，调用 MiniMax 音乐生成 |
| `gui` | `app/gui.py` | CustomTkinter 桌面 GUI |
| `video_api` | `app/api/v1/video.py` | 视频分析 API（SSE 流式） |
| `music_api` | `app/api/v1/music.py` | 音乐生成 API |
| `logger` | `app/common/logger.py` | 日志配置（文件 + 控制台） |

## 工作流程

1. **视频分析** — 加载视频文件，以 Base64 编码传入 Qwen3.6-plus 模型
2. **参数提取** — 模型输出 JSON：mood、energy、style、instruments、description
3. **Prompt 构建** — 将结构化参数转换为 MiniMax 音乐生成 prompt
4. **音乐生成** — 调用 MiniMax Music2.6 API 生成 MP3
5. **预览下载** — GUI 内置播放器或下载到本地

## 环境配置

### 依赖安装

```bash
pip install -e .
# 或使用 uv
uv sync
```

### 环境变量

创建 `.env` 文件：

```env
# DashScope (Qwen video analysis)
QWEN_API_KEY=your_qwen_api_key

# MiniMax (Music generation)
MINIMAX_API_KEY=your_minimax_api_key
MINIMAX_BASE_URL=https://api.minimaxi.com/v1
```

## 使用方式

### GUI 桌面应用

```bash
python main.py
# 或直接
python -m app.gui
```

操作流程：
1. 点击选择视频文件
2. 可选：输入音乐方向提示
3. 点击 **Analyze Video** 分析视频
4. 点击 **Generate Music** 生成音乐（约 2 分钟）
5. 点击 **Play** 预览或 **Download** 下载

### FastAPI 服务

```bash
uvicorn app.main:app --reload
```

#### API 端点

**视频分析**
```bash
POST /api/v1/video/analyze
Content-Type: application/json

{
  "video_url": "/path/to/video.mp4",
  "music_prompt_hint": "upbeat background music"
}
```
响应：SSE 流式输出

**音乐生成**
```bash
POST /api/v1/music/generate
Content-Type: application/json

{
  "description": "Uplifting Adventure, cinematic orchestral, epic journey...",
  "extra_prompt": "add more drums"
}
```

## 项目结构

```
music_creator/
├── app/
│   ├── agents/
│   │   ├── video_agent.py      # 视频分析 agent
│   │   └── music_agent.py      # 音乐生成 agent
│   │   ├── api/v1/
│   │   │   ├── video.py        # 视频 API
│   │   │   └── music.py        # 音乐 API
│   │   ├── common/
│   │   │   └── logger.py       # 日志模块
│   │   ├── gui.py             # GUI 入口
│   │   └── main.py            # FastAPI 入口
│   ├── main.py                # 项目根入口
│   └── gui.py
├── resources/
│   └── logs/                  # 日志目录
├── 音乐文件/                  # 生成音乐保存目录
├── 视频文件/                  # 测试视频目录
├── pyproject.toml
└── README.md
```

## 技术栈

| 类别 | 技术 |
|------|------|
| GUI | CustomTkinter |
| API | FastAPI + Uvicorn |
| 视频分析 | DashScope (Qwen3.6-plus) |
| 音乐生成 | MiniMax Music2.6 |
| 音视频处理 | OpenCV, MoviePy, Pygame |
| 编排 | LangChain, LangGraph |

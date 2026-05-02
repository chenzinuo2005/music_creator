import os
import base64
import cv2
import dashscope
import asyncio
from dashscope import MultiModalConversation
from app.common.logger import logger
from dotenv import load_dotenv

load_dotenv()

dashscope.base_http_api_url = "https://dashscope.aliyuncs.com/api/v1"


VIDEO_ANALYSIS_PROMPT = """你是一个专业的视频音乐匹配AI。请分析这段视频，输出音乐创作参数。

## 输出要求
输出JSON格式，包含：
- mood: 音乐情绪主调（英文，1-3词）
- energy: 能量曲线（low-to-high/high-to-low/wave）
- style: 音乐风格建议（英文单词或短语）
- instruments: 乐器建议（英文，逗号分隔）
- description: 一段英文描述整体音乐走向和氛围变化

## 示例
{
  "mood": "Uplifting Adventure",
  "energy": "low-to-high",
  "style": "cinematic orchestral",
  "instruments": "piano, strings, percussion",
  "description": "Epic journey with building tension and triumphant finale, featuring powerful drums and soaring melodies"
}"""


def _get_video_duration(video_path: str) -> float:
    """获取视频时长（秒）"""
    cap = cv2.VideoCapture(video_path)
    if not cap.isOpened():
        return 0.0
    frame_count = cap.get(cv2.CAP_PROP_FRAME_COUNT)
    fps = cap.get(cv2.CAP_PROP_FPS)
    cap.release()
    if fps > 0:
        return frame_count / fps
    return 0.0


def _analyze_sync(video_path: str, music_prompt_hint: str):
    """同步调用 DashScope SDK"""
    if os.path.isfile(video_path):
        with open(video_path, "rb") as f:
            b64 = base64.b64encode(f.read()).decode("utf-8")
        video_content = f"data:video/mp4;base64,{b64}"
    else:
        video_content = video_path

    prompt = VIDEO_ANALYSIS_PROMPT

    if music_prompt_hint:
        prompt += f"\n\n用户补充要求：{music_prompt_hint}"

    messages = [
        {
            "role": "user",
            "content": [
                {"video": video_content, "fps": 2},
                {"text": prompt}
            ]
        }
    ]

    response = MultiModalConversation.call(
        api_key=os.getenv("QWEN_API_KEY"),
        model="qwen3.6-plus-2026-04-02",
        messages=messages
    )

    if response.status_code == 200:
        content = response.output.choices[0].message.content
        if content:
            return content[0].get("text", "")
    return f"视频理解失败: {getattr(response, 'message', str(response))}"


async def analyze_video(video_url: str, music_prompt_hint: str):
    logger.info(f"[视频理解] video_url: {video_url}")
    try:
        result = await asyncio.get_running_loop().run_in_executor(
            None, _analyze_sync, video_url, music_prompt_hint
        )
        yield result
    except Exception as e:
        logger.error(f"[视频理解错误]: {str(e)}")
        yield f"视频理解失败: {str(e)}"

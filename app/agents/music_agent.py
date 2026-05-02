import os
import asyncio
import json
import re
import requests
from app.common.logger import logger
from dotenv import load_dotenv

load_dotenv()

MINIMAX_BASE_URL = os.getenv("MINIMAX_BASE_URL", "https://api.minimaxi.com/v1")
MINIMAX_API_KEY = os.getenv("MINIMAX_API_KEY")


MUSIC_CONVERSION_PROMPT = """将视频分析JSON转换为MiniMax音乐生成prompt。

## 输入格式
{
  "mood": "情绪",
  "energy": "能量曲线",
  "style": "风格",
  "instruments": "乐器",
  "description": "整体描述"
}

## 输出要求
- 直接输出英文描述
- 逗号分隔风格
- 包含mood、style、instruments、description

## 示例
输入: mood=Uplifting Adventure, style=cinematic orchestral, instruments=piano, strings, percussion, description=Epic journey with building tension and triumphant finale
输出: Uplifting Adventure, cinematic orchestral, epic journey with building tension, triumphant finale, piano strings percussion"""


def _parse_video_analysis(analysis_text: str) -> dict:
    """从视频分析文本中提取JSON数据"""
    json_match = re.search(r'\{[^{}]*(?:\{[^{}]*\}[^{}]*)*\}', analysis_text, re.DOTALL)
    if json_match:
        try:
            return json.loads(json_match.group())
        except json.JSONDecodeError:
            pass
    return {}


def _convert_to_music_prompt(analysis_json: dict, extra_hint: str = None) -> str:
    """将结构化分析转换为MiniMax音乐生成prompt"""
    mood = analysis_json.get("mood", "")
    style = analysis_json.get("style", "")
    instruments = analysis_json.get("instruments", "")
    description = analysis_json.get("description", "")

    parts = []
    if mood:
        parts.append(mood)
    if style:
        parts.append(style)
    if description:
        parts.append(description)
    if instruments:
        parts.append(instruments)

    prompt = ", ".join(parts)

    if extra_hint:
        prompt += f". Additional: {extra_hint}"

    return prompt


def _sync_generate_music(description: str, extra_prompt: str = None):
    headers = {
        "Authorization": f"Bearer {MINIMAX_API_KEY}",
        "Content-Type": "application/json"
    }

    duration_match = re.search(r'(\d+\.?\d*)\s*seconds?', description)
    duration_seconds = float(duration_match.group(1)) if duration_match else None

    payload = {
        "model": "music-2.6",
        "prompt": description,
        "is_instrumental": True,
        "audio_setting": {"sample_rate": 44100, "bitrate": 256000, "format": "mp3"},
        "output_format": "url"
    }

    response = requests.post(
        f"{MINIMAX_BASE_URL}/music_generation",
        headers=headers, json=payload, timeout=600
    )
    response.raise_for_status()
    return response.json()


async def generate_music(video_analysis_result: str, extra_prompt: str = None):
    logger.info(f"[音乐生成] 开始转换视频分析结果...")

    analysis_json = _parse_video_analysis(video_analysis_result)
    if not analysis_json:
        logger.warning(f"[音乐生成] JSON解析失败，使用原始文本")
        analysis_json = {"mood": video_analysis_result}

    music_prompt = _convert_to_music_prompt(analysis_json, extra_prompt)
    logger.info(f"[音乐生成] 生成prompt: {music_prompt[:100]}...")

    loop = asyncio.get_running_loop()
    result = await loop.run_in_executor(None, _sync_generate_music, music_prompt, extra_prompt)
    logger.info(f"[音乐生成完成] result: {result}")
    return result

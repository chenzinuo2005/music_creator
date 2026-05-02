from fastapi import APIRouter
from pydantic import BaseModel
from app.agents.music_agent import generate_music

router = APIRouter()


class MusicGenerateRequest(BaseModel):
    description: str
    extra_prompt: str | None = None


@router.post("/music/generate")
async def music_generate(request: MusicGenerateRequest):
    """音乐生成接口 — 调用 MiniMax Music2.6，返回 JSON 结果"""
    result = await generate_music(request.description, request.extra_prompt)

    if result is None:
        return {"error": "生成失败，未收到响应"}

    return result

from fastapi import APIRouter
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from app.agents.video_agent import analyze_video

router = APIRouter()


class VideoAnalyzeRequest(BaseModel):
    video_url: str
    music_prompt_hint: str


@router.post("/video/analyze")
async def video_analyze(request: VideoAnalyzeRequest):
    """视频理解接口 - 流式返回分析结果"""
    async def generate_sse():
        async for chunk in analyze_video(request.video_url, request.music_prompt_hint):
            yield f"data: {chunk}\n\n"
    return StreamingResponse(
        generate_sse(),
        media_type="text/event-stream"
    )

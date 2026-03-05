import asyncio
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import HTMLResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel
import logging
import yt_dlp

app = FastAPI(title="Podkaster")
logger = logging.getLogger(__name__)
app.mount("/static", StaticFiles(directory="app/static"), name="static")
templates = Jinja2Templates(directory="app/templates")


class StreamRequest(BaseModel):
    url: str


def get_audio_url(youtube_url: str) -> tuple[str, str]:
    """Получаем прямую ссылку на аудио поток и название видео"""
    ydl_opts = {
        "format": "bestaudio/best",
        "quiet": True,
        "noplaylist": True,
    }
    logger.info(f'получили ссыль: {youtube_url}')
    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        info = ydl.extract_info(youtube_url, download=False)
        title = info.get("title", "audio")
        audio_url = info["url"]
    logger.info(f'обработали в dlp url: {audio_url}, название {title}')
    return audio_url, title

@app.get("/", response_class=HTMLResponse)
async def index(request: Request):
    return templates.TemplateResponse(request=request, name="index.html")


@app.post("/get-stream-url")
async def get_stream_url(data: StreamRequest):
    """
    Возвращает прямую ссылку на аудио поток.
    Эту ссылку можно вставить в VLC или любой другой плеер.
    """
    try:
        loop = asyncio.get_event_loop()
        audio_url, title = await loop.run_in_executor(
            None, lambda: get_audio_url(data.url)
        )
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Ошибка: {str(e)}")
    logger.info(f'начинаем стримить')
    return {
        "stream_url": audio_url,
        "title": title,
    }


@app.get("/stream")
async def stream_audio(url: str):
    import httpx
    import unicodedata
    import re

    try:
        loop = asyncio.get_event_loop()
        audio_url, title = await loop.run_in_executor(
            None, lambda: get_audio_url(url)
        )
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Ошибка: {str(e)}")

    # Убираем кириллицу и спецсимволы из заголовка
    safe_title = unicodedata.normalize('NFKD', title)
    safe_title = safe_title.encode('ascii', 'ignore').decode('ascii')
    safe_title = re.sub(r'[^\w\s-]', '', safe_title).strip() or "audio"

    async def audio_generator():
        async with httpx.AsyncClient(timeout=None) as client:
            async with client.stream("GET", audio_url) as response:
                async for chunk in response.aiter_bytes(chunk_size=8192):
                    yield chunk
    logger.info('отдаем стрим')
    return StreamingResponse(
        audio_generator(),
        media_type="audio/mpeg",
        headers={"Content-Disposition": f'inline; filename="{safe_title}.mp3"'},
    )

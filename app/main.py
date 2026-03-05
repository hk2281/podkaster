import os
import uuid
import asyncio
from pathlib import Path
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse, HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from fastapi import Request
from pydantic import BaseModel
import yt_dlp

app = FastAPI(title="YouTube to MP3")

# Папка для скачанных файлов
DOWNLOAD_DIR = Path("downloads")
DOWNLOAD_DIR.mkdir(exist_ok=True)

app.mount("/static", StaticFiles(directory="app/static"), name="static")
templates = Jinja2Templates(directory="app/templates")


class DownloadRequest(BaseModel):
    url: str


@app.get("/", response_class=HTMLResponse)
async def index(request: Request):
    return templates.TemplateResponse(request=request, name="index.html")


@app.post("/download")
async def download_mp3(data: DownloadRequest):
    url = data.url

    # Уникальное имя файла чтобы не было конфликтов
    file_id = str(uuid.uuid4())
    output_path = DOWNLOAD_DIR / file_id

    ydl_opts = {
        "format": "bestaudio/best",
        "outtmpl": str(output_path) + ".%(ext)s",
        "noplaylist": True,
        "quiet": True,
        "postprocessors": [
            {
                "key": "FFmpegExtractAudio",
                "preferredcodec": "mp3",
                "preferredquality": "320",
            },
            {
                "key": "FFmpegMetadata",
                "add_metadata": True,
            },
        ],
    }

    try:
        # Запускаем в отдельном потоке чтобы не блокировать event loop
        loop = asyncio.get_event_loop()
        await loop.run_in_executor(None, lambda: _download(url, ydl_opts))
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Ошибка загрузки: {str(e)}")

    mp3_file = Path(str(output_path) + ".mp3")

    if not mp3_file.exists():
        raise HTTPException(status_code=500, detail="Файл не был создан")

    return FileResponse(
        path=mp3_file,
        media_type="audio/mpeg",
        filename=mp3_file.name,
        content_disposition_type="attachment",
    )


def _download(url: str, ydl_opts: dict):
    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        ydl.download([url])

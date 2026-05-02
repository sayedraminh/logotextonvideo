import uuid
import shutil
import logging
import asyncio
from pathlib import Path
from typing import Optional

from fastapi import FastAPI, File, UploadFile, Form, HTTPException
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, PlainTextResponse
from fastapi.middleware.cors import CORSMiddleware

# Configure logging
logging.basicConfig(
    level=logging.DEBUG,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

app = FastAPI(title="Video Logo Overlay API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

TEMP_DIR = Path("temp_files")
TEMP_DIR.mkdir(exist_ok=True)

# Cleanup delay in seconds (1 minute)
CLEANUP_DELAY = 60
DEFAULT_VIDEO_EXTENSION = ".mp4"

FONT_COLOR_MAP = {
    "white": "white",
    "black": "black",
    "yellow": "yellow",
    "red": "red",
    "cyan": "cyan",
    "pink": "#ff69b4",
}


def schedule_cleanup(request_dir: Path):
    """Schedule cleanup of a request directory after CLEANUP_DELAY seconds."""
    async def delayed_cleanup():
        await asyncio.sleep(CLEANUP_DELAY)
        try:
            if request_dir.exists():
                shutil.rmtree(request_dir)
                logger.info(f"Cleaned up temp directory: {request_dir}")
        except Exception as e:
            logger.error(f"Failed to clean up {request_dir}: {e}")
    
    asyncio.create_task(delayed_cleanup())


def format_validation_error(exc: RequestValidationError) -> str:
    messages = []
    for error in exc.errors():
        location = ".".join(str(part) for part in error.get("loc", []) if part != "body")
        if location:
            messages.append(f"{location}: {error['msg']}")
        else:
            messages.append(error["msg"])
    return "; ".join(messages) if messages else "Invalid request"


def parse_opacity(raw_opacity: Optional[str]) -> float:
    if raw_opacity is None or raw_opacity.strip() == "":
        return 1.0

    try:
        return max(0.0, min(1.0, float(raw_opacity)))
    except ValueError as exc:
        raise HTTPException(
            status_code=400,
            detail="opacity must be a float between 0.0 and 1.0",
        ) from exc


def resolve_font_color(raw_font_color: str) -> str:
    normalized = raw_font_color.strip().lower()
    return FONT_COLOR_MAP.get(normalized, raw_font_color.strip())


def escape_drawtext_text(value: str) -> str:
    return (
        value.replace("\\", "\\\\")
        .replace(":", "\\:")
        .replace(",", "\\,")
        .replace(";", "\\;")
        .replace("'", "\\'")
        .replace("%", "\\%")
        .replace("\n", "\\n")
    )


def escape_drawtext_option(value: str) -> str:
    return value.replace("\\", "\\\\").replace(":", "\\:").replace("'", "\\'")


def safe_upload_suffix(filename: Optional[str]) -> str:
    """Return only a file extension for temporary input files."""
    if not filename:
        return DEFAULT_VIDEO_EXTENSION

    suffix = Path(filename.replace("\\", "/")).suffix
    return suffix if suffix else DEFAULT_VIDEO_EXTENSION


def normalize_video_download_filename(filename: Optional[str], prefix: str = "processed_") -> str:
    """Normalize a user-provided upload filename into a safe MP4 download name."""
    raw_name = (filename or "video").replace("\\", "/").rsplit("/", 1)[-1].strip()
    if not raw_name or raw_name in {".", ".."}:
        raw_name = "video"

    stem = Path(raw_name).stem if Path(raw_name).suffix else raw_name
    stem = stem.strip().lstrip(".") or "video"

    return f"{prefix}{stem}{DEFAULT_VIDEO_EXTENSION}"


@app.exception_handler(HTTPException)
async def http_exception_handler(_, exc: HTTPException):
    return PlainTextResponse(str(exc.detail), status_code=exc.status_code)


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(_, exc: RequestValidationError):
    return PlainTextResponse(format_validation_error(exc), status_code=422)


@app.post("/overlay")
async def overlay_video(
    video: UploadFile = File(..., description="Video file to process"),
    logo: Optional[UploadFile] = File(None, description="PNG logo file"),
    text: Optional[str] = Form(None, description="Text to overlay"),
    x: int = Form(..., description="X position of overlay"),
    y: int = Form(..., description="Y position of overlay"),
    size: int = Form(..., description="Size of the overlay (width for logo, font size for text)"),
    font_color: str = Form("white", description="Font color for text overlay"),
    opacity: Optional[str] = Form(None, description="Overlay opacity (0.0 to 1.0)"),
    font_family: Optional[str] = Form(None, description="Font family for text overlay"),
):
    """
    Overlay a logo or text on a video at specified position and size.
    
    Either provide a logo file OR text, not both.
    """
    logger.info("=" * 60)
    logger.info("New overlay request received")
    logger.info(f"Video filename: {video.filename}")
    logger.info(f"Logo provided: {logo is not None}")
    logger.info(f"Text provided: {text}")
    logger.info(f"Position: x={x}, y={y}")
    logger.info(f"Size: {size}")
    logger.info(f"Font color: {font_color}")
    opacity_value = parse_opacity(opacity)
    logger.info(f"Opacity: {opacity_value}")
    logger.info(f"Font family: {font_family}")
    
    if not logo and not text:
        logger.error("Neither logo nor text provided")
        raise HTTPException(status_code=400, detail="Either logo or text must be provided")
    
    if logo and text:
        logger.error("Both logo and text provided")
        raise HTTPException(status_code=400, detail="Provide either logo or text, not both")

    request_id = str(uuid.uuid4())
    request_dir = TEMP_DIR / request_id
    request_dir.mkdir(exist_ok=True)
    logger.info(f"Request ID: {request_id}")
    logger.info(f"Working directory: {request_dir}")

    try:
        video_ext = safe_upload_suffix(video.filename)
        video_path = request_dir / f"input{video_ext}"
        content = await video.read()
        with open(video_path, "wb") as f:
            f.write(content)
        logger.info(f"Video saved: {video_path} ({len(content)} bytes)")

        output_path = request_dir / f"output{DEFAULT_VIDEO_EXTENSION}"

        if logo:
            logo_path = request_dir / "logo.png"
            logo_content = await logo.read()
            with open(logo_path, "wb") as f:
                f.write(logo_content)
            logger.info(f"Logo saved: {logo_path} ({len(logo_content)} bytes)")
            
            if len(logo_content) == 0:
                logger.error("Logo file is empty!")
                raise HTTPException(status_code=400, detail="Logo file is empty")

            filter_complex = (
                f"[1:v]scale={size}:-1,format=rgba,"
                f"colorchannelmixer=aa={opacity_value}[logo];"
                f"[0:v][logo]overlay={x}:{y}:format=auto"
            )
            logger.info(f"Filter complex: {filter_complex}")
            
            cmd = [
                "ffmpeg", "-y",
                "-i", str(video_path),
                "-i", str(logo_path),
                "-filter_complex", filter_complex,
                "-map_metadata", "-1",  # Strip all metadata
                "-fflags", "+bitexact",  # Reproducible output
                "-flags:v", "+bitexact",
                "-flags:a", "+bitexact",
                "-c:a", "aac",  # Re-encode audio to strip metadata
                "-b:a", "192k",
                str(output_path)
            ]
        else:
            escaped_text = escape_drawtext_text(text)
            resolved_font_color = resolve_font_color(font_color)
            font = font_family.strip() if font_family and font_family.strip() else "Arial"
            escaped_font = escape_drawtext_option(font)
            
            filter_complex = (
                f"drawtext=text='{escaped_text}':"
                f"x={x}:y={y}:"
                f"fontsize={size}:"
                f"fontcolor={resolved_font_color}@{opacity_value}:"
                f"font='{escaped_font}'"
            )
            logger.info(f"Video filter: {filter_complex}")
            
            cmd = [
                "ffmpeg", "-y",
                "-i", str(video_path),
                "-vf", filter_complex,
                "-map_metadata", "-1",  # Strip all metadata
                "-fflags", "+bitexact",  # Reproducible output
                "-flags:v", "+bitexact",
                "-flags:a", "+bitexact",
                "-c:a", "aac",  # Re-encode audio to strip metadata
                "-b:a", "192k",
                str(output_path)
            ]

        logger.info(f"FFmpeg command: {' '.join(cmd)}")
        
        # Use async subprocess to not block event loop (allows concurrent processing)
        process = await asyncio.create_subprocess_exec(
            *cmd,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE
        )
        stdout, stderr = await process.communicate()
        
        logger.info(f"FFmpeg return code: {process.returncode}")
        if stdout:
            logger.debug(f"FFmpeg stdout: {stdout.decode()}")
        if stderr:
            logger.info(f"FFmpeg stderr: {stderr.decode()}")
        
        if process.returncode != 0:
            logger.error(f"FFmpeg failed with code {process.returncode}")
            raise HTTPException(
                status_code=500, 
                detail=f"FFmpeg error: {stderr.decode()}"
            )

        if not output_path.exists():
            logger.error("Output file was not created")
            raise HTTPException(status_code=500, detail="Failed to create output video")

        output_size = output_path.stat().st_size
        logger.info(f"Output video created: {output_path} ({output_size} bytes)")
        logger.info("=" * 60)

        # Schedule cleanup after 1 minute
        schedule_cleanup(request_dir)
        logger.info(f"Scheduled cleanup for {request_dir} in {CLEANUP_DELAY} seconds")

        return FileResponse(
            path=str(output_path),
            media_type="video/mp4",
            filename=normalize_video_download_filename(video.filename),
            background=None
        )

    except HTTPException:
        # Clean up immediately on error
        if request_dir.exists():
            shutil.rmtree(request_dir)
            logger.info(f"Cleaned up {request_dir} after error")
        raise
    except Exception as e:
        logger.exception(f"Unexpected error: {e}")
        # Clean up immediately on error
        if request_dir.exists():
            shutil.rmtree(request_dir)
            logger.info(f"Cleaned up {request_dir} after error")
        raise HTTPException(status_code=500, detail=str(e))


@app.on_event("shutdown")
async def cleanup():
    """Clean up temp files on shutdown."""
    if TEMP_DIR.exists():
        shutil.rmtree(TEMP_DIR)


@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {"status": "healthy"}

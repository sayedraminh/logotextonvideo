# Logo/Text on Video API

A FastAPI server that overlays logos or text on videos using FFmpeg, with a Next.js frontend for visual positioning.

## Features

- **Logo overlay** - Add PNG logos to videos at any position and size
- **Text overlay** - Add custom text with configurable font size, color, font family, and opacity
- **Visual editor** - Drag and resize overlays in real-time preview
- **Opacity preview** - Test watermark alpha in the frontend before submitting
- **Metadata stripping** - Output videos are clean for social media (TikTok, Instagram, YouTube)
- **CORS enabled** - Ready for frontend integration

## Quick Start

### Backend (FastAPI)

```bash
# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Run server
uvicorn main:app --reload --port 8000
uvicorn main:app --host 0.0.0.0 --port 8080 --workers 4
```

### Railway Deployment

The repository includes Railway config for both builders:

- `railpack.json` for Railway's default Railpack builder
- `nixpacks.toml` for legacy Nixpacks deployments

Both configs install FFmpeg and start the FastAPI app on Railway's `$PORT`:

```bash
uvicorn main:app --host 0.0.0.0 --port $PORT
```

### Frontend (Next.js)

```bash
cd frontend
pnpm install
pnpm dev --port 3001
```

Set `NEXT_PUBLIC_OVERLAY_API_URL` if your API is not running on `http://localhost:8000`.

## Requirements

- Python 3.8+
- FFmpeg (must be installed and in PATH)
- Node.js 18+ (for frontend)

### Install FFmpeg

```bash
# macOS
brew install ffmpeg

# Ubuntu/Debian
sudo apt install ffmpeg

# Windows (via Chocolatey)
choco install ffmpeg
```

## API Usage

### POST `/overlay`

Overlay a logo or text on a video.

**Parameters (multipart/form-data):**

| Parameter    | Type    | Required | Description |
|--------------|---------|----------|-------------|
| video        | File    | Yes      | Video file to process |
| logo         | File    | No*      | PNG logo to overlay |
| text         | String  | No*      | Text to overlay |
| x            | Integer | Yes      | X position (pixels) |
| y            | Integer | Yes      | Y position (pixels) |
| size         | Integer | Yes      | Width for logo / font size for text |
| font_color   | String  | No       | Text color (default: white) |
| font_family  | String  | No       | Text font family (default: Arial) |
| opacity      | Float   | No       | Overlay alpha from 0.0 to 1.0 (default: 1.0) |

*Either `logo` OR `text` must be provided.

**Success response:** raw processed MP4 bytes with HTTP 200

Returned download filenames are normalized to MP4. For example, an uploaded file named `string` is returned as `processed_string.mp4`, and directory components from upload filenames are ignored.

**Error response:** non-200 with a plain text error body

### Example

```bash
curl -X POST "http://localhost:8000/overlay" \
  -F "video=@input.mp4" \
  -F "logo=@logo.png" \
  -F "x=50" \
  -F "y=50" \
  -F "size=100" \
  -F "opacity=0.5" \
  --output result.mp4
```

The Next.js frontend includes `opacity` and `font_family` controls plus a request preview card so you can manually test the exact multipart payload your app sends.

## Documentation

See [API_DOCUMENTATION.md](API_DOCUMENTATION.md) for full API details.

## License

MIT

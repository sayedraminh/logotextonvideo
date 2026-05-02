# Video Logo Overlay API Documentation

A FastAPI server that overlays logos or text on videos using FFmpeg.

---

## Overview

This API accepts a video file along with either a PNG logo or text, plus position/size parameters. It uses FFmpeg to overlay the content at the specified coordinates and returns the processed video.

---

## Base URL

```
http://localhost:8000
```

---

## Endpoints

### POST `/overlay`

Overlays a logo (PNG) or text on a video at a specified position and size.

#### Request

**Content-Type:** `multipart/form-data`

| Parameter    | Type   | Required | Description |
|--------------|--------|----------|-------------|
| `video`      | File   | Yes      | Video file to process (mp4, mov, etc.) |
| `logo`       | File   | No*      | PNG logo file to overlay |
| `text`       | String | No*      | Text to overlay on the video |
| `x`          | Integer| Yes      | X position (pixels from left edge) |
| `y`          | Integer| Yes      | Y position (pixels from top edge) |
| `size`       | Integer| Yes      | Width of logo (px) OR font size for text |
| `font_color` | String | No       | Text color (default: "white"). Accepts `white`, `black`, `yellow`, `red`, `cyan`, `pink`, or compatible FFmpeg colors |
| `font_family`| String | No       | Font family for text overlays (default: `Arial`) |
| `opacity`    | Float  | No       | Overlay alpha from `0.0` to `1.0`. Missing values default to `1.0` and values are clamped to `[0, 1]` |

> *Either `logo` OR `text` must be provided, but not both.

#### Response

**Success (200):**
- Returns the processed video file as `video/mp4`
- Filename: `processed_{safe_original_stem}.mp4`
- Extensionless upload names are normalized. For example, `string` becomes `processed_string.mp4`.
- Directory components from upload filenames are ignored before the response filename is generated.

**Error (400):**
```text
Either logo or text must be provided
```

**Error (500):**
```text
FFmpeg error: {error_message}
```

---

### GET `/health`

Health check endpoint.

#### Response

```json
{
  "status": "healthy"
}
```

---

## Example Usage

### cURL - Logo Overlay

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

### cURL - Text Overlay

```bash
curl -X POST "http://localhost:8000/overlay" \
  -F "video=@input.mp4" \
  -F "text=My Watermark" \
  -F "x=100" \
  -F "y=100" \
  -F "size=48" \
  -F "opacity=0.6" \
  -F "font_color=yellow" \
  -F "font_family=Verdana" \
  --output result.mp4
```

### JavaScript/Fetch

```javascript
const formData = new FormData();
formData.append("video", videoFile);
formData.append("logo", logoFile);
formData.append("x", "50");
formData.append("y", "50");
formData.append("size", "100");
formData.append("opacity", "0.5");

const response = await fetch("http://localhost:8000/overlay", {
  method: "POST",
  body: formData,
});

if (response.ok) {
  const blob = await response.blob();
  const url = URL.createObjectURL(blob);
  // Use url for video playback or download
} else {
  const errorText = await response.text();
  throw new Error(errorText);
}
```

---

## How It Works

1. **Upload:** Client sends video + logo/text + position parameters via multipart form
2. **Process:** Server saves files temporarily, then runs FFmpeg:
   - **Logo:** Scales the PNG to the requested pixel width, converts it to RGBA, applies alpha with `colorchannelmixer`, then overlays at `x:y`
   - **Text:** Uses `drawtext` to render text at `x:y` with the requested font size, font family, and `fontcolor@opacity`
3. **Return:** Server streams the processed video back to the client
4. **Cleanup:** Temp files are cleaned up on server shutdown

### FFmpeg Commands Used

**Logo overlay:**
```bash
ffmpeg -y -i input.mp4 -i logo.png \
  -filter_complex "[1:v]scale={size}:-1,format=rgba,colorchannelmixer=aa={opacity}[logo];[0:v][logo]overlay={x}:{y}:format=auto" \
  -map_metadata -1 -fflags +bitexact -flags:v +bitexact -flags:a +bitexact \
  -c:a aac -b:a 192k output.mp4
```

**Text overlay:**
```bash
ffmpeg -y -i input.mp4 \
  -vf "drawtext=text='{text}':x={x}:y={y}:fontsize={size}:fontcolor={font_color}@{opacity}:font='{font_family}'" \
  -map_metadata -1 -fflags +bitexact -flags:v +bitexact -flags:a +bitexact \
  -c:a aac -b:a 192k output.mp4
```

### Metadata Stripping

All output videos have metadata stripped for social media compatibility:
- `-map_metadata -1` - Removes all metadata (encoder info, timestamps, etc.)
- `-fflags +bitexact` - Produces reproducible output without unique identifiers
- `-flags:v/a +bitexact` - Removes encoder-specific markers from video/audio streams
- Audio is re-encoded to AAC to strip embedded metadata

---

## Requirements

- **Python 3.8+**
- **FFmpeg** must be installed and available in PATH
- Python packages: `fastapi`, `uvicorn`, `python-multipart`

### Install FFmpeg

```bash
# macOS
brew install ffmpeg

# Ubuntu/Debian
sudo apt install ffmpeg

# Windows (via Chocolatey)
choco install ffmpeg
```

---

## Running the Server

```bash
# Install dependencies
pip install -r requirements.txt

# Start server
uvicorn main:app --reload --port 8000
```

Railway starts the server with:

```bash
uvicorn main:app --host 0.0.0.0 --port $PORT
```

---

## Notes

- The `size` parameter controls **width** for logos (height scales proportionally) and **font size** for text
- Position coordinates (x, y) are in **pixels** from the video's top-left corner
- `opacity` is optional; missing values render fully opaque
- CORS is enabled for all origins (configurable in `main.py`)
- Swagger docs available at `http://localhost:8000/docs`

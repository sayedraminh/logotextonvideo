# Overlay Processor — New Parameters

The `/overlay` endpoint now receives additional form-data fields that need to be supported.

## Existing Parameters (unchanged)

| Field | Type | Description |
|-------|------|-------------|
| `video` | file | MP4 video file |
| `x` | int | Top-left X position in pixels |
| `y` | int | Top-left Y position in pixels |
| `size` | int | Overlay width in pixels (for logos) or font size in pixels (for text) |
| `logo` | file | PNG logo file (image overlays only) |
| `text` | string | Watermark text (text overlays only) |
| `font_color` | string | Text color name: `white`, `black`, `yellow`, `red`, `cyan`, `pink` |

## New Parameters to Add

### `opacity` (float, 0.0–1.0)

- **Always sent** for both logo and text overlays.
- `1.0` = fully opaque (default), `0.0` = fully transparent.
- Apply this to the overlay layer before compositing onto the video frame.

### `font_family` (string)

- **Sent only for text overlays** (when `text` is present).
- Possible values: `Arial`, `Helvetica`, `Times New Roman`, `Georgia`, `Verdana`, `Impact`, `Comic Sans MS`, `Courier New`.
- Use this as the font when rendering the text. Fall back to `Arial` if the font is unavailable.

## Example Request (text overlay)

```
POST /overlay
Content-Type: multipart/form-data

video: <video.mp4>
x: 169
y: 1172
size: 36
opacity: 0.6
text: @catjackson77
font_color: white
font_family: Verdana
```

## Example Request (logo overlay)

```
POST /overlay
Content-Type: multipart/form-data

video: <video.mp4>
x: 50
y: 1100
size: 180
opacity: 0.8
logo: <logo.png>
```

"""Upload validation: magic bytes, size, strip EXIF, re-encode."""

from __future__ import annotations

import io
from dataclasses import dataclass

from PIL import Image, ImageOps

ALLOWED = {
    b"\x89PNG\r\n\x1a\n": "image/png",
    b"\xff\xd8\xff": "image/jpeg",
    b"RIFF": "image/webp",  # refine below
}
MAX_DIM = 4096


@dataclass
class PreparedImage:
    content: bytes
    mime: str
    width: int
    height: int


def detect_mime(data: bytes) -> str | None:
    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        return "image/png"
    if data.startswith(b"\xff\xd8\xff"):
        return "image/jpeg"
    if data.startswith(b"RIFF") and b"WEBP" in data[:16]:
        return "image/webp"
    return None


def prepare_upload(data: bytes, max_bytes: int) -> PreparedImage:
    if len(data) > max_bytes:
        raise ValueError(f"file too large (max {max_bytes} bytes)")
    mime = detect_mime(data)
    if mime is None:
        raise ValueError("unsupported image type (need PNG/JPEG/WebP)")

    img = Image.open(io.BytesIO(data))
    img = ImageOps.exif_transpose(img)  # apply then we drop EXIF on save
    if img.width > MAX_DIM or img.height > MAX_DIM:
        raise ValueError(f"dimensions too large (max {MAX_DIM}px)")

    # re-encode as PNG without EXIF
    rgb = img.convert("RGBA" if img.mode in ("RGBA", "LA") else "RGB")
    buf = io.BytesIO()
    rgb.save(buf, format="PNG", optimize=True)
    out = buf.getvalue()
    if len(out) > max_bytes:
        # shortcut: one quality shrink pass via JPEG if still huge
        buf = io.BytesIO()
        rgb.convert("RGB").save(buf, format="JPEG", quality=85, optimize=True)
        out = buf.getvalue()
        mime = "image/jpeg"
    else:
        mime = "image/png"
    return PreparedImage(content=out, mime=mime, width=rgb.width, height=rgb.height)

"""Fotoğraf ve kısa video doğrulama ve optimizasyon yardımcıları."""

from __future__ import annotations

import io
import struct
from dataclasses import dataclass
from typing import Any

from PIL import Image, ImageOps, UnidentifiedImageError

MAX_MEDIA_BYTES = 12 * 1024 * 1024  # En fazla 12 MB medya dosyası
MAX_VIDEO_SECONDS = 20.0            # En fazla 20 saniye video süresi
MAX_IMAGE_EDGE = 1280               # Gemini gecikme ve zaman aşımını önlemek için optimize boyut
IMAGE_TYPES = {"image/png", "image/jpeg", "image/webp"}
VIDEO_TYPES = {"video/mp4", "video/webm", "video/quicktime"}


class MediaError(Exception):
    """Medya doğrulama veya hazırlama hatası."""


@dataclass
class PreparedMedia:
    kind: str               # "image" | "video"
    data: bytes
    mime_type: str
    filename: str
    original_bytes: int
    prepared_bytes: int
    duration_seconds: float | None = None
    summary: str = ""


def _read_mp4_duration(raw: bytes) -> float | None:
    """Harici kütüphane olmadan MP4 `mvhd` atomundan yaklaşık video süresini okur."""
    idx = raw.find(b"mvhd")
    if idx == -1 or idx + 28 > len(raw):
        return None
    try:
        version = raw[idx + 4]
        if version == 0 and idx + 24 <= len(raw):
            timescale, duration = struct.unpack(">II", raw[idx + 16 : idx + 24])
            if timescale > 0:
                return round(duration / timescale, 2)
        elif version == 1 and idx + 36 <= len(raw):
            timescale, duration = struct.unpack(">IQ", raw[idx + 24 : idx + 36])
            if timescale > 0:
                return round(duration / timescale, 2)
    except struct.error:
        return None
    return None


def prepare_image(raw: bytes, filename: str = "photo.jpg") -> PreparedMedia:
    """Fotoğrafı doğrular, EXIF yönünü düzeltir ve hızlı analiz için sıkıştırır."""
    if len(raw) > MAX_MEDIA_BYTES:
        raise MediaError("Fotoğraf boyutu en fazla 12 MB olabilir.")
    try:
        with Image.open(io.BytesIO(raw)) as img:
            img = ImageOps.exif_transpose(img)
            if img.mode not in ("RGB", "L"):
                img = img.convert("RGB")
            elif img.mode == "L":
                img = img.convert("RGB")
            w, h = img.size
            if max(w, h) > MAX_IMAGE_EDGE:
                img.thumbnail((MAX_IMAGE_EDGE, MAX_IMAGE_EDGE), Image.Resampling.LANCZOS)
            out = io.BytesIO()
            img.save(out, format="JPEG", quality=82, optimize=True)
            compressed = out.getvalue()
            nw, nh = img.size
    except (UnidentifiedImageError, OSError, ValueError):
        raise MediaError("Görsel okunamadı. Geçerli bir PNG, JPG veya WebP dosyası yükleyin.") from None

    return PreparedMedia(
        kind="image",
        data=compressed,
        mime_type="image/jpeg",
        filename=filename,
        original_bytes=len(raw),
        prepared_bytes=len(compressed),
        summary=f"Fotoğraf ({nw}x{nh}, {len(compressed) // 1024} KB)",
    )


def prepare_video(raw: bytes, mime_type: str, filename: str = "video.mp4") -> PreparedMedia:
    """Kısa videoyu boyut (<=12 MB) ve süre (<=20 sn) kurallarına göre doğrular."""
    if len(raw) > MAX_MEDIA_BYTES:
        raise MediaError("Video boyutu en fazla 12 MB olabilir.")
    if mime_type not in VIDEO_TYPES:
        raise MediaError("Desteklenen video biçimleri: MP4, WebM veya MOV.")

    duration = _read_mp4_duration(raw) if mime_type in ("video/mp4", "video/quicktime") else None
    if duration is not None and duration > MAX_VIDEO_SECONDS:
        raise MediaError(f"Video süresi {duration:.1f} sn. Güvenli analiz için en fazla 20 saniye yükleyin.")

    dur_label = f", ~{duration:.1f} sn" if duration is not None else ""
    return PreparedMedia(
        kind="video",
        data=raw,
        mime_type=mime_type,
        filename=filename,
        original_bytes=len(raw),
        prepared_bytes=len(raw),
        duration_seconds=duration,
        summary=f"Video ({len(raw) // 1024} KB{dur_label})",
    )


def prepare_uploaded_media(uploaded: Any) -> PreparedMedia | None:
    """Streamlit UploadedFile nesnesini doğrular ve analiz için hazırlar."""
    if uploaded is None:
        return None
    mime = getattr(uploaded, "type", "") or ""
    name = getattr(uploaded, "name", "medya") or "medya"
    raw = uploaded.getvalue()
    if not raw:
        raise MediaError("Yüklenen dosya boş.")

    if mime in IMAGE_TYPES or name.lower().endswith((".png", ".jpg", ".jpeg", ".webp")):
        return prepare_image(raw, filename=name)
    if mime in VIDEO_TYPES or name.lower().endswith((".mp4", ".webm", ".mov")):
        inferred_mime = mime if mime in VIDEO_TYPES else "video/mp4"
        return prepare_video(raw, mime_type=inferred_mime, filename=name)

    raise MediaError("Desteklenmeyen dosya türü. PNG/JPG/WebP fotoğraf veya MP4/WebM/MOV video yükleyin.")

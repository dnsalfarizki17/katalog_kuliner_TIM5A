"""Validasi & sanitasi gambar upload.

- Gambar harus dapat di-decode oleh Pillow (bukan hanya cek ekstensi/MIME klien).
- Dibatasi ukuran berkas dan jumlah piksel (anti decompression bomb).
- Disimpan ulang tanpa metadata EXIF/GPS karena gambar akhir dapat menjadi publik di IPFS.
"""
from __future__ import annotations

import hashlib
import io
from dataclasses import dataclass

from PIL import Image, ImageOps, UnidentifiedImageError

from ..config import get_settings

FORMAT_MIME = {"JPEG": "image/jpeg", "PNG": "image/png", "WEBP": "image/webp"}
FORMAT_EXT = {"JPEG": "jpg", "PNG": "png", "WEBP": "webp"}


class InvalidImage(ValueError):
    pass


@dataclass
class CleanImage:
    data: bytes
    format: str
    mime: str
    ext: str
    width: int
    height: int
    sha256: str


def sanitize_image(raw: bytes) -> CleanImage:
    s = get_settings()
    if not raw:
        raise InvalidImage("Berkas kosong.")
    if len(raw) > s.max_upload_bytes:
        raise InvalidImage(f"Ukuran berkas melebihi batas {s.max_upload_bytes // (1024 * 1024)} MB.")
    Image.MAX_IMAGE_PIXELS = s.max_image_pixels
    allowed = {f.strip().upper() for f in s.allowed_image_formats.split(",")}
    try:
        with Image.open(io.BytesIO(raw)) as probe:
            fmt = (probe.format or "").upper()
            if fmt not in allowed:
                raise InvalidImage(f"Format {fmt or 'tidak dikenal'} tidak didukung (boleh: {', '.join(sorted(allowed))}).")
            probe.verify()  # deteksi berkas terpotong/rusak
        with Image.open(io.BytesIO(raw)) as im:
            im.load()
            im = ImageOps.exif_transpose(im)  # terapkan orientasi sebelum EXIF dibuang
            w, h = im.size
            if w < 32 or h < 32:
                raise InvalidImage("Dimensi gambar terlalu kecil (minimal 32x32 piksel).")
            if fmt == "JPEG" and im.mode not in ("RGB", "L"):
                im = im.convert("RGB")
            buf = io.BytesIO()
            save_kwargs = {"quality": 92, "optimize": True} if fmt in ("JPEG", "WEBP") else {"optimize": True}
            im.save(buf, format=fmt, **save_kwargs)  # tanpa exif= -> metadata dibuang
    except InvalidImage:
        raise
    except (UnidentifiedImageError, OSError, SyntaxError, Image.DecompressionBombError, ValueError) as e:
        raise InvalidImage("Berkas bukan gambar yang valid atau rusak.") from e
    data = buf.getvalue()
    return CleanImage(data, fmt, FORMAT_MIME[fmt], FORMAT_EXT[fmt], w, h, hashlib.sha256(data).hexdigest())

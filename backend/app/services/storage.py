"""Private local storage for validated PNG and JPEG images."""

import io
import os
import re
import warnings
from pathlib import Path
from typing import BinaryIO
from uuid import uuid4

from fastapi import UploadFile
from PIL import Image, ImageOps, UnidentifiedImageError

from app.config import get_settings

PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"
JPEG_SIGNATURE = b"\xff\xd8\xff"
KEY_PATTERN = re.compile(r"^[0-9a-f]{32}\.(?:png|jpg)$")


class InvalidImageError(ValueError):
    """The bytes are not a decodable PNG or JPEG image."""


class ImageTooLargeError(ValueError):
    """The uploaded or normalized image exceeds the configured size limit."""


class InvalidStorageKeyError(ValueError):
    """The storage key is not a generated image key or escapes the upload directory."""


class ImageStorage:
    def __init__(self, upload_dir: Path, max_bytes: int):
        if max_bytes < 1:
            raise ValueError("max_bytes debe ser positivo")
        self.upload_dir = upload_dir.resolve()
        self.max_bytes = max_bytes

    def _path(self, storage_key: str) -> Path:
        if not KEY_PATTERN.fullmatch(storage_key):
            raise InvalidStorageKeyError("Clave de almacenamiento no válida")
        target = (self.upload_dir / storage_key).resolve()
        if not target.is_relative_to(self.upload_dir):
            raise InvalidStorageKeyError("La ruta sale de UPLOAD_DIR")
        return target

    def save(self, file: UploadFile | BinaryIO) -> str:
        """Save normalized image bytes and return a random key, never the client filename."""
        stream = file.file if isinstance(file, UploadFile) else file
        source = stream.read(self.max_bytes + 1)
        if len(source) > self.max_bytes:
            raise ImageTooLargeError("La imagen supera el tamaño máximo")
        if source.startswith(PNG_SIGNATURE):
            image_format, suffix = "PNG", "png"
        elif source.startswith(JPEG_SIGNATURE):
            image_format, suffix = "JPEG", "jpg"
        else:
            raise InvalidImageError("Solo se aceptan imágenes PNG o JPEG reales")

        try:
            with warnings.catch_warnings():
                warnings.simplefilter("error", Image.DecompressionBombWarning)
                with Image.open(io.BytesIO(source)) as image:
                    if image.format != image_format:
                        raise InvalidImageError("El contenido no coincide con la firma")
                    image.verify()
                with Image.open(io.BytesIO(source)) as image:
                    image.load()
                    oriented = ImageOps.exif_transpose(image)
                    if image_format == "JPEG":
                        oriented = oriented.convert("L" if oriented.mode == "L" else "RGB")
                    elif oriented.mode not in ("1", "L", "LA", "RGB", "RGBA", "I;16"):
                        has_alpha = "A" in oriented.getbands() or "transparency" in oriented.info
                        oriented = oriented.convert("RGBA" if has_alpha else "RGB")
                    clean = Image.frombytes(oriented.mode, oriented.size, oriented.tobytes())
                    output = io.BytesIO()
                    clean.save(output, format=image_format)
        except (OSError, ValueError, UnidentifiedImageError, Image.DecompressionBombWarning) as exc:
            raise InvalidImageError("La imagen no se puede decodificar") from exc

        encoded = output.getvalue()
        if len(encoded) > self.max_bytes:
            raise ImageTooLargeError("La imagen procesada supera el tamaño máximo")

        storage_key = f"{uuid4().hex}.{suffix}"
        self.upload_dir.mkdir(parents=True, exist_ok=True)
        target = self._path(storage_key)
        temporary = self.upload_dir / f".{storage_key}.part"
        try:
            descriptor = os.open(temporary, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
            with os.fdopen(descriptor, "wb") as handle:
                handle.write(encoded)
            temporary.replace(target)
        finally:
            temporary.unlink(missing_ok=True)
        return storage_key

    def open(self, storage_key: str) -> BinaryIO:
        """Return a binary file handle; the caller must close it."""
        return self._path(storage_key).open("rb")

    def delete(self, storage_key: str) -> None:
        self._path(storage_key).unlink(missing_ok=True)


def _configured_storage() -> ImageStorage:
    settings = get_settings()
    return ImageStorage(Path(settings.upload_dir), settings.max_upload_bytes)


def save(file: UploadFile | BinaryIO) -> str:
    return _configured_storage().save(file)


def open(storage_key: str) -> BinaryIO:
    return _configured_storage().open(storage_key)


def delete(storage_key: str) -> None:
    _configured_storage().delete(storage_key)

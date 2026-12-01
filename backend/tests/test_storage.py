"""Synthetic image tests for private local storage."""

import io

import pytest
from fastapi import UploadFile
from PIL import Image
from starlette.datastructures import UploadFile as StarletteUploadFile

from app.services.storage import (
    ImageStorage,
    ImageTooLargeError,
    InvalidImageError,
    InvalidStorageKeyError,
)


def image_bytes(image_format="PNG", exif=None):
    output = io.BytesIO()
    image = Image.new("RGB", (4, 4), "red")
    options = {"exif": exif} if exif is not None else {}
    image.save(output, format=image_format, **options)
    return output.getvalue()


def test_save_open_and_delete_png_with_generated_key(tmp_path):
    storage = ImageStorage(tmp_path / "uploads", max_bytes=1024 * 1024)
    file = UploadFile(
        file=io.BytesIO(image_bytes()),
        filename="misleading.txt",
        headers={"content-type": "text/plain"},
    )

    key = storage.save(file)

    assert key.endswith(".png")
    assert "misleading" not in key
    with storage.open(key) as stored, Image.open(stored) as image:
        assert image.format == "PNG"
        assert image.size == (4, 4)
    storage.delete(key)
    storage.delete(key)
    assert not (tmp_path / "uploads" / key).exists()


def test_jpeg_exif_is_removed(tmp_path):
    exif = Image.Exif()
    exif[0x010E] = "synthetic marker"
    storage = ImageStorage(tmp_path / "uploads", max_bytes=1024 * 1024)

    key = storage.save(io.BytesIO(image_bytes("JPEG", exif=exif)))

    assert key.endswith(".jpg")
    with storage.open(key) as stored, Image.open(stored) as image:
        assert image.format == "JPEG"
        assert len(image.getexif()) == 0


def test_accepts_starlette_upload_file_used_by_fastapi(tmp_path):
    storage = ImageStorage(tmp_path / "uploads", max_bytes=1024 * 1024)
    file = StarletteUploadFile(file=io.BytesIO(image_bytes()), filename="scan.png")

    key = storage.save(file)

    assert (storage.upload_dir / key).is_file()


def test_16_bit_png_pixels_are_preserved(tmp_path):
    pixels = bytes([1, 0, 2, 0, 3, 0, 4, 0])
    original = Image.frombytes("I;16", (2, 2), pixels)
    source = io.BytesIO()
    original.save(source, format="PNG")
    storage = ImageStorage(tmp_path / "uploads", max_bytes=1024 * 1024)

    key = storage.save(io.BytesIO(source.getvalue()))

    with storage.open(key) as stored, Image.open(stored) as image:
        assert image.mode == "I;16"
        assert image.tobytes() == pixels


@pytest.mark.parametrize("content", [b"not an image", b"\x89PNG\r\n\x1a\ntruncated"])
def test_false_extension_or_broken_image_is_rejected(tmp_path, content):
    storage = ImageStorage(tmp_path / "uploads", max_bytes=1024 * 1024)
    file = UploadFile(file=io.BytesIO(content), filename="scan.png")

    with pytest.raises(InvalidImageError):
        storage.save(file)
    assert not storage.upload_dir.exists()


def test_oversized_file_is_rejected_without_writing(tmp_path):
    storage = ImageStorage(tmp_path / "uploads", max_bytes=16)

    with pytest.raises(ImageTooLargeError):
        storage.save(io.BytesIO(image_bytes()))
    assert not storage.upload_dir.exists()


@pytest.mark.parametrize("key", ["../outside.png", "/outside.png", "C:/outside.png", "bad.png"])
def test_path_traversal_and_non_generated_keys_are_rejected(tmp_path, key):
    storage = ImageStorage(tmp_path / "uploads", max_bytes=1024)
    outside = tmp_path / "outside.png"
    outside.write_bytes(b"synthetic marker")

    with pytest.raises(InvalidStorageKeyError):
        storage.open(key)
    with pytest.raises(InvalidStorageKeyError):
        storage.delete(key)
    assert outside.exists()


def test_generated_file_stays_inside_upload_dir(tmp_path):
    upload_dir = tmp_path / "uploads"
    storage = ImageStorage(upload_dir, max_bytes=1024 * 1024)

    key = storage.save(io.BytesIO(image_bytes()))

    saved = (upload_dir / key).resolve()
    assert saved.is_relative_to(upload_dir.resolve())
    assert saved.is_file()
    assert len(list(upload_dir.iterdir())) == 1

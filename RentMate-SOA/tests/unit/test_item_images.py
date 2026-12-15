"""Checking uploaded item photos: type detection and size limit."""

import io

import pytest
from werkzeug.datastructures import FileStorage

from backend.marketplace.modules.catalog.images import (
    MAX_IMAGE_BYTES,
    ImageTooLarge,
    InvalidImage,
    detect_image_type,
    read_upload,
)

JPEG = b"\xff\xd8\xff\xe0" + b"\x00" * 20
PNG = b"\x89PNG\r\n\x1a\n" + b"\x00" * 20
WEBP = b"RIFF\x24\x00\x00\x00WEBPVP8 " + b"\x00" * 20


def _upload(content, filename="photo.jpg"):
    return FileStorage(stream=io.BytesIO(content), filename=filename)


@pytest.mark.parametrize(
    ("content", "expected"),
    [(JPEG, "jpg"), (PNG, "png"), (WEBP, "webp")],
)
def test_detects_supported_types(content, expected):
    assert detect_image_type(content[:12]) == expected


@pytest.mark.parametrize(
    "content",
    [
        b"",
        b"hello world, not an image",
        b"GIF89a" + b"\x00" * 10,
        b"%PDF-1.7" + b"\x00" * 10,
        b"<svg xmlns='http://www.w3.org/2000/svg'/>",
        b"RIFF\x24\x00\x00\x00WAVEfmt ",  # RIFF, but audio
        b"\x89PNG",  # truncated signature
    ],
)
def test_rejects_other_content(content):
    assert detect_image_type(content[:12]) is None


def test_type_comes_from_content_not_filename():
    content, extension = read_upload(_upload(PNG, filename="holiday.jpg"))

    assert extension == "png"
    assert content == PNG


def test_text_named_like_an_image_is_rejected():
    with pytest.raises(InvalidImage):
        read_upload(_upload(b"just text", filename="camera.png"))


def test_file_at_the_limit_is_accepted():
    content = JPEG + b"\x00" * (MAX_IMAGE_BYTES - len(JPEG))

    data, extension = read_upload(_upload(content))

    assert len(data) == MAX_IMAGE_BYTES
    assert extension == "jpg"


def test_file_over_the_limit_is_rejected():
    content = JPEG + b"\x00" * (MAX_IMAGE_BYTES - len(JPEG) + 1)

    with pytest.raises(ImageTooLarge):
        read_upload(_upload(content))

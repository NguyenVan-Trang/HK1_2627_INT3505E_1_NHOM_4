"""Item photo files: checking uploads and keeping them on disk.

Files are stored under UPLOAD_FOLDER/items/ with a server-generated name
(a UUID plus the extension of the detected type), so a client never chooses
a path. The type is detected from the file's first bytes, not from its name
or the Content-Type the client sent.

Only this module knows that photos live on the local disk. Moving them to
object storage (S3, Cloudinary...) means replacing save_image_file,
delete_image_file and the route that serves them.
"""

import logging
import os
from uuid import uuid4

from flask import Blueprint, current_app, send_from_directory

logger = logging.getLogger(__name__)


MAX_IMAGE_BYTES = 5 * 1024 * 1024
MAX_IMAGES_PER_ITEM = 8
ITEMS_SUBFOLDER = "items"
PUBLIC_PREFIX = "/uploads/items/"

media_api = Blueprint("media", __name__)


class InvalidImage(Exception):
    pass


class ImageTooLarge(Exception):
    pass


def detect_image_type(header):
    """Return "jpg", "png" or "webp" for a supported image, otherwise None."""
    if header.startswith(b"\xff\xd8\xff"):
        return "jpg"
    if header.startswith(b"\x89PNG\r\n\x1a\n"):
        return "png"
    if len(header) >= 12 and header[:4] == b"RIFF" and header[8:12] == b"WEBP":
        return "webp"
    return None


def read_upload(file_storage):
    """Read one uploaded file and check it. Return (bytes, extension)."""
    content = file_storage.read(MAX_IMAGE_BYTES + 1)
    if len(content) > MAX_IMAGE_BYTES:
        raise ImageTooLarge
    extension = detect_image_type(content[:12])
    if extension is None:
        raise InvalidImage
    return content, extension


def _items_folder():
    folder = os.path.join(current_app.config["UPLOAD_FOLDER"], ITEMS_SUBFOLDER)
    os.makedirs(folder, exist_ok=True)
    return folder


def save_image_file(content, extension):
    """Write the file and return its public URL."""
    filename = f"{uuid4()}.{extension}"
    with open(os.path.join(_items_folder(), filename), "wb") as handle:
        handle.write(content)
    return PUBLIC_PREFIX + filename


def delete_image_file(image_url):
    """Remove the file behind a URL made by save_image_file, if it is there."""
    if not image_url.startswith(PUBLIC_PREFIX):
        return
    filename = os.path.basename(image_url[len(PUBLIC_PREFIX):])
    path = os.path.join(current_app.config["UPLOAD_FOLDER"], ITEMS_SUBFOLDER, filename)
    try:
        os.remove(path)
    except FileNotFoundError:
        pass
    except OSError:
        # The database row is already gone, so the photo is no longer listed.
        # A file that cannot be removed now (e.g. still open on Windows) is
        # only left behind on disk; that must not fail the request.
        logger.warning("Could not delete image file %s", path, exc_info=True)


@media_api.route(PUBLIC_PREFIX + "<path:filename>", methods=["GET"])
def serve_item_image(filename):
    # send_from_directory refuses paths that leave the folder (404).
    response = send_from_directory(
        os.path.join(current_app.config["UPLOAD_FOLDER"], ITEMS_SUBFOLDER),
        filename,
        max_age=86400,
    )
    response.headers["X-Content-Type-Options"] = "nosniff"
    return response

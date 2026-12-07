"""pygame.image.load: an image's name and size, read from its file's header.

The page draws the pixels, so Python never decodes them. The name is the
image's path under the game's images/ folder, without its extension.
"""
import os
import struct

from .surface import ImageSurface


def load(file, namehint=""):
    from . import error
    if hasattr(file, "read"):
        head, name = file.read(64 * 1024), os.path.splitext(namehint or "image")[0]
    else:
        path = os.fspath(file)
        with open(path, "rb") as f:
            head = f.read(64 * 1024)
        name = _name(path)
    size = image_size(head)
    if size is None:
        raise error("Unsupported image format")
    return ImageSurface(name, size)


def save(surface, file, namehint=""):
    raise NotImplementedError("Saving images isn't available in the browser.")


def _name(path):
    from .. import loaders
    root = os.path.join(os.path.abspath(loaders.root), "images")
    path = os.path.abspath(path)
    rel = os.path.relpath(path, root) if path.startswith(root + os.sep) else os.path.basename(path)
    return os.path.splitext(rel)[0].replace(os.sep, "/")


def image_size(head):
    """(width, height) from the first bytes of a PNG, GIF, JPEG or BMP, or None."""
    if head[:8] == b"\x89PNG\r\n\x1a\n" and head[12:16] == b"IHDR":
        return struct.unpack(">II", head[16:24])
    if head[:6] in (b"GIF87a", b"GIF89a"):
        return struct.unpack("<HH", head[6:10])
    if head[:2] == b"BM" and len(head) >= 26:
        w, h = struct.unpack("<ii", head[18:26])
        return w, abs(h)
    if head[:2] == b"\xff\xd8":
        return _jpeg_size(head)
    return None


def _jpeg_size(data):
    i = 2
    while i + 9 < len(data):
        if data[i] != 0xFF:
            return None
        marker = data[i + 1]
        if marker in (0xD8, 0x01) or 0xD0 <= marker <= 0xD7:
            i += 2
            continue
        (length,) = struct.unpack(">H", data[i + 2:i + 4])
        # Start-of-frame markers carry the size; C4, C8 and CC are not frames.
        if 0xC0 <= marker <= 0xCF and marker not in (0xC4, 0xC8, 0xCC):
            h, w = struct.unpack(">HH", data[i + 5:i + 9])
            return w, h
        i += 2 + length
    return None

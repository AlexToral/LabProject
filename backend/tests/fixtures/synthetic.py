"""In-memory PNG fixture with synthetic pixels and no patient data."""

import io

from PIL import Image


def png_bytes(color: str = "blue") -> bytes:
    output = io.BytesIO()
    Image.new("RGB", (8, 8), color).save(output, format="PNG")
    return output.getvalue()

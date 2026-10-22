"""Conversión y compresión JPEG sin alterar el archivo de entrada."""
import io
from pathlib import Path

from PIL import Image

from comprimir_whatsapp import resize_for_mobile


def encode_jpeg(image: Image.Image, *, quality=82, max_side=1600) -> bytes:
    if not 1 <= quality <= 95 or (max_side is not None and max_side <= 0):
        raise ValueError("Calidad o resolución no válidas.")
    background = Image.new("RGBA", image.size, "white")
    background.alpha_composite(image.convert("RGBA"))
    prepared = background.convert("RGB")
    if max_side is not None:
        prepared = resize_for_mobile(prepared, max_side=max_side)
    buffer = io.BytesIO()
    prepared.save(buffer, "JPEG", quality=quality, optimize=True, progressive=True,
                  icc_profile=image.info.get("icc_profile"))
    return buffer.getvalue()


def save_jpeg(encoded: bytes, output: Path) -> None:
    output = Path(output)
    if output.suffix.lower() not in (".jpg", ".jpeg"):
        raise ValueError("Elegir un nombre con extensión .jpg o .jpeg.")
    destination = output.open("xb")
    try:
        with destination:
            destination.write(encoded)
    except OSError:
        output.unlink(missing_ok=True)
        raise

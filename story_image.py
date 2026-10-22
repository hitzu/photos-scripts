"""Renderizado de Stories independiente de la interfaz gráfica."""
from pathlib import Path

from PIL import Image, ImageFilter, ImageOps

STORY_SIZE = (1080, 1920)


def load_image(path: Path) -> Image.Image:
    with Image.open(path) as image:
        return ImageOps.exif_transpose(image).convert("RGBA")


def render_story(image: Image.Image, *, mode="fit", zoom=1.0,
                 offset=(0.0, 0.0), size=STORY_SIZE) -> Image.Image:
    if mode not in ("fit", "fill") or not 1 <= zoom <= 3:
        raise ValueError("Modo o ampliación no válidos.")
    source = Image.new("RGBA", image.size, (32, 32, 32, 255))
    source.alpha_composite(image.convert("RGBA"))
    source = source.convert("RGB")
    width, height = size
    scale_fn = min if mode == "fit" else max
    scale = scale_fn(width / source.width, height / source.height) * zoom
    x = (width - source.width * scale) * (1 + max(-1, min(1, offset[0]))) / 2
    y = (height - source.height * scale) * (1 + max(-1, min(1, offset[1]))) / 2
    background = ImageOps.fit(source, size, method=Image.Resampling.LANCZOS)
    background = background.filter(ImageFilter.GaussianBlur(width / 30))
    # La transformación inversa evita crear imágenes intermedias enormes al ampliar.
    foreground = source.convert("RGBA").transform(
        size, Image.Transform.AFFINE, (1 / scale, 0, -x / scale, 0, 1 / scale, -y / scale),
        resample=Image.Resampling.BICUBIC, fillcolor=(0, 0, 0, 0),
    )
    background.paste(foreground, mask=foreground.getchannel("A"))
    return background


def export_story(image: Image.Image, output: Path, **settings) -> None:
    output = Path(output)
    formats = {".png": "PNG", ".jpg": "JPEG", ".jpeg": "JPEG"}
    if output.suffix.lower() not in formats:
        raise ValueError("Elegir un archivo PNG o JPEG.")
    result = render_story(image, **settings)
    # La creación exclusiva protege tanto el original como cualquier archivo existente.
    with output.open("xb") as destination:
        try:
            result.save(destination, format=formats[output.suffix.lower()], quality=95)
        except Exception:
            output.unlink(missing_ok=True)
            raise

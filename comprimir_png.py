#!/usr/bin/env python3
"""
Comprime PNGs (redimensiona y optimiza) manteniendo transparencia.
Salida numerada: 1.png, 2.png, ...

Uso:
    python comprimir_png.py /ruta/a/carpeta_con_pngs

Opcional:
    python comprimir_png.py /ruta/a/carpeta_con_pngs --output png_ready
"""

from __future__ import annotations

import argparse
from pathlib import Path
from typing import Iterable

from PIL import Image, ImageOps


SUPPORTED_EXTENSIONS = {".png"}


def find_images(folder: Path, recursive: bool = True) -> list[Path]:
    if recursive:
        files: Iterable[Path] = folder.rglob("*")
    else:
        files = folder.glob("*")
    return sorted(
        p for p in files if p.is_file() and p.suffix.lower() in SUPPORTED_EXTENSIONS
    )


def resize_for_mobile(image: Image.Image, max_side: int = 1600) -> Image.Image:
    width, height = image.size
    longest_side = max(width, height)
    if longest_side <= max_side:
        return image

    scale = max_side / float(longest_side)
    new_size = (int(width * scale), int(height * scale))
    return image.resize(new_size, Image.Resampling.LANCZOS)


def prepare_for_png_save(image: Image.Image) -> Image.Image:
    """Conserva alpha; convierte modos con paleta/transparencia a RGBA."""
    if image.mode == "P":
        if "transparency" in image.info:
            return image.convert("RGBA")
        return image.convert("RGBA")
    if image.mode in ("RGBA", "LA", "RGB", "L"):
        return image
    return image.convert("RGBA")


def compress_png(
    image_path: Path,
    output_path: Path,
    max_side: int = 1600,
    compress_level: int = 6,
) -> None:
    with Image.open(image_path) as img:
        img = ImageOps.exif_transpose(img)
        img = resize_for_mobile(img, max_side=max_side)
        img = prepare_for_png_save(img)

        output_path.parent.mkdir(parents=True, exist_ok=True)
        img.save(
            output_path,
            format="PNG",
            optimize=True,
            compress_level=compress_level,
        )


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Comprimir PNGs redimensionando y optimizando, con transparencia."
    )
    parser.add_argument(
        "input_folder",
        type=Path,
        help="Carpeta con los PNG a procesar.",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=None,
        help="Carpeta de salida. Por defecto: <input_folder>/png_ready",
    )
    parser.add_argument(
        "--no-recursive",
        action="store_true",
        help="No buscar imágenes en subcarpetas.",
    )
    parser.add_argument(
        "--compress-level",
        type=int,
        default=6,
        help="Nivel de compresión zlib PNG (0-9). Default: 6",
    )
    parser.add_argument(
        "--max-side",
        type=int,
        default=1600,
        help="Tamaño máximo del lado más largo. Default: 1600",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()

    input_folder = args.input_folder.expanduser().resolve()
    if not input_folder.exists() or not input_folder.is_dir():
        raise SystemExit(f"No existe la carpeta: {input_folder}")

    output_folder = (
        args.output.expanduser().resolve()
        if args.output
        else input_folder / "png_ready"
    )

    compress_level = max(0, min(args.compress_level, 9))
    max_side = max(320, args.max_side)

    images = find_images(input_folder, recursive=not args.no_recursive)
    if not images:
        raise SystemExit("No se encontraron archivos PNG en la carpeta.")

    for index, image_path in enumerate(images, start=1):
        target_path = output_folder / f"{index}.png"
        compress_png(
            image_path=image_path,
            output_path=target_path,
            max_side=max_side,
            compress_level=compress_level,
        )

    print(f"Listo. Se procesaron {len(images)} PNG en: {output_folder}")


if __name__ == "__main__":
    main()

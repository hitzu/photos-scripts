#!/usr/bin/env python3
"""
Comprime fotos a un nivel tipo WhatsApp y las numera: 1.jpg, 2.jpg, ...

Uso:
    python comprimir_whatsapp.py /ruta/a/fotos_to_resize

Opcional:
    python comprimir_whatsapp.py /ruta/a/fotos_to_resize --output whatsapp_ready
"""

from __future__ import annotations

import argparse
from pathlib import Path
from typing import Iterable

from PIL import Image, ImageOps


SUPPORTED_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp", ".bmp", ".tif", ".tiff"}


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


def compress_whatsapp_like(
    image_path: Path,
    output_path: Path,
    quality: int = 82,
    max_side: int = 1600,
) -> None:
    with Image.open(image_path) as img:
        # Corrige orientación EXIF para evitar fotos giradas.
        img = ImageOps.exif_transpose(img)
        img = resize_for_mobile(img, max_side=max_side)

        # JPEG requiere RGB.
        if img.mode not in ("RGB", "L"):
            img = img.convert("RGB")

        output_path.parent.mkdir(parents=True, exist_ok=True)
        img.save(
            output_path,
            format="JPEG",
            quality=quality,
            optimize=True,
            progressive=True,
        )


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Comprimir fotos con calidad tipo WhatsApp y numerarlas."
    )
    parser.add_argument(
        "input_folder",
        type=Path,
        help="Carpeta con las fotos a procesar (ej: fotos_to_resize).",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=None,
        help="Carpeta de salida. Por defecto: <input_folder>/whatsapp_ready",
    )
    parser.add_argument(
        "--no-recursive",
        action="store_true",
        help="No buscar imágenes en subcarpetas.",
    )
    parser.add_argument(
        "--quality",
        type=int,
        default=82,
        help="Calidad JPEG (1-95). Default: 82",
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
        else input_folder / "whatsapp_ready"
    )

    quality = max(1, min(args.quality, 95))
    max_side = max(320, args.max_side)

    images = find_images(input_folder, recursive=not args.no_recursive)
    if not images:
        raise SystemExit("No se encontraron imágenes compatibles en la carpeta.")

    for index, image_path in enumerate(images, start=1):
        target_name = f"{index}.jpg"
        target_path = output_folder / target_name
        compress_whatsapp_like(
            image_path=image_path,
            output_path=target_path,
            quality=quality,
            max_side=max_side,
        )

    print(f"Listo. Se procesaron {len(images)} imágenes en: {output_folder}")


if __name__ == "__main__":
    main()

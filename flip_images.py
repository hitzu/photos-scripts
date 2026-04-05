#!/usr/bin/env python3
"""
Voltea horizontalmente todas las imágenes de una carpeta.
Si se pasa --output, guarda las copias volteadas ahí. Si no, modifica en sitio.

Uso:
  python flip_images.py /ruta/a/carpeta
  python flip_images.py /ruta/a/carpeta --output /ruta/salida
"""

import argparse
import sys
from pathlib import Path

from PIL import Image


VALID_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp", ".bmp"}


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Voltea horizontalmente las imágenes de una carpeta."
    )
    parser.add_argument(
        "folder",
        type=Path,
        help="Carpeta con las fotos.",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=None,
        help="Carpeta de salida. Si se omite, modifica en sitio.",
    )
    args = parser.parse_args()

    folder = args.folder.expanduser().resolve()
    if not folder.is_dir():
        print(f"Error: '{folder}' no es una carpeta válida.")
        sys.exit(1)

    output_dir = args.output.expanduser().resolve() if args.output else None
    if output_dir:
        output_dir.mkdir(parents=True, exist_ok=True)

    total = 0

    for filepath in sorted(folder.iterdir()):
        if not filepath.is_file() or filepath.suffix.lower() not in VALID_EXTENSIONS:
            continue

        try:
            with Image.open(filepath) as img:
                flipped = img.transpose(Image.FLIP_LEFT_RIGHT)
                save_path = (output_dir / filepath.name) if output_dir else filepath
                flipped.save(save_path)

            print(f"  Volteada: {filepath.name}")
            total += 1

        except Exception as e:
            print(f"  Error procesando {filepath.name}: {e}")

    print(f"\nListo. {total} imágenes volteadas.")


if __name__ == "__main__":
    main()

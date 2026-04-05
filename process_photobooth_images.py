#!/usr/bin/env python3
"""
process_photobooth_images.py

Procesa fotos por lote para:
- Voltear horizontalmente
- Aplicar zoom/crop proporcional
- Reescalar al tamaño original
- Guardar en carpeta de salida

Ejemplo:
python process_photobooth_images.py ./input ./output --flip --zoom 1.08
python process_photobooth_images.py ./input ./output --zoom 1.10 --offset-x -30 --offset-y 10
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Iterable

from PIL import Image, ImageOps


VALID_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp"}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Procesa fotos del photobooth por lote."
    )
    parser.add_argument(
        "input_folder",
        type=Path,
        help="Carpeta de entrada con las fotos originales.",
    )
    parser.add_argument(
        "output_folder",
        type=Path,
        help="Carpeta de salida donde se guardarán las fotos procesadas.",
    )
    parser.add_argument(
        "--flip",
        action="store_true",
        help="Voltear horizontalmente las imágenes.",
    )
    parser.add_argument(
        "--zoom",
        type=float,
        default=1.0,
        help="Zoom proporcional. 1.0 = sin recorte. Ej: 1.08, 1.10, 1.12",
    )
    parser.add_argument(
        "--offset-x",
        type=int,
        default=0,
        help="Desplazamiento horizontal del centro del crop, en píxeles.",
    )
    parser.add_argument(
        "--offset-y",
        type=int,
        default=0,
        help="Desplazamiento vertical del centro del crop, en píxeles.",
    )
    parser.add_argument(
        "--overwrite",
        action="store_true",
        help="Sobrescribir archivos en salida si ya existen.",
    )
    return parser.parse_args()


def iter_image_files(folder: Path) -> Iterable[Path]:
    for path in sorted(folder.iterdir()):
        if path.is_file() and path.suffix.lower() in VALID_EXTENSIONS:
            yield path


def clamp(value: int, min_value: int, max_value: int) -> int:
    return max(min_value, min(value, max_value))


def apply_zoom_crop(
    image: Image.Image,
    zoom: float,
    offset_x: int = 0,
    offset_y: int = 0,
) -> Image.Image:
    """
    Aplica un crop proporcional simulando zoom:
    - zoom=1.0 => no cambia
    - zoom>1.0 => recorta y luego reescala al tamaño original
    """
    if zoom <= 1.0:
        return image.copy()

    original_width, original_height = image.size

    crop_width = int(round(original_width / zoom))
    crop_height = int(round(original_height / zoom))

    if crop_width <= 0 or crop_height <= 0:
        raise ValueError(f"Zoom inválido: {zoom}")

    center_x = original_width // 2 + offset_x
    center_y = original_height // 2 + offset_y

    left = center_x - crop_width // 2
    top = center_y - crop_height // 2

    max_left = original_width - crop_width
    max_top = original_height - crop_height

    left = clamp(left, 0, max_left)
    top = clamp(top, 0, max_top)

    right = left + crop_width
    bottom = top + crop_height

    cropped = image.crop((left, top, right, bottom))
    resized = cropped.resize((original_width, original_height), Image.LANCZOS)
    return resized


def process_image(
    input_path: Path,
    output_path: Path,
    flip: bool,
    zoom: float,
    offset_x: int,
    offset_y: int,
) -> None:
    with Image.open(input_path) as img:
        # Corrige orientación EXIF si existe
        img = ImageOps.exif_transpose(img)

        # Conserva modo compatible
        original_mode = img.mode

        if flip:
            img = ImageOps.mirror(img)

        img = apply_zoom_crop(
            image=img,
            zoom=zoom,
            offset_x=offset_x,
            offset_y=offset_y,
        )

        # JPEG no soporta alpha
        ext = output_path.suffix.lower()
        save_kwargs = {}

        if ext in {".jpg", ".jpeg"}:
            if img.mode in ("RGBA", "LA", "P"):
                background = Image.new("RGB", img.size, (255, 255, 255))
                if img.mode == "P":
                    img = img.convert("RGBA")
                background.paste(img, mask=img.split()[-1] if "A" in img.mode else None)
                img = background
            elif img.mode != "RGB":
                img = img.convert("RGB")

            save_kwargs["quality"] = 95
            save_kwargs["optimize"] = True

        else:
            # Para PNG/WEBP no forzamos RGB salvo que haga falta
            if original_mode == "P" and img.mode == "P":
                img = img.convert("RGBA")

        output_path.parent.mkdir(parents=True, exist_ok=True)
        img.save(output_path, **save_kwargs)


def main() -> int:
    args = parse_args()

    input_folder: Path = args.input_folder
    output_folder: Path = args.output_folder

    if not input_folder.exists() or not input_folder.is_dir():
        print(f"❌ La carpeta de entrada no existe o no es válida: {input_folder}")
        return 1

    if args.zoom < 1.0:
        print("❌ --zoom debe ser >= 1.0")
        return 1

    output_folder.mkdir(parents=True, exist_ok=True)

    image_files = list(iter_image_files(input_folder))
    if not image_files:
        print(f"⚠️ No se encontraron imágenes válidas en: {input_folder}")
        return 0

    processed = 0
    failed = 0

    print("📸 Iniciando procesamiento...")
    print(f"   Entrada : {input_folder}")
    print(f"   Salida  : {output_folder}")
    print(f"   Flip    : {args.flip}")
    print(f"   Zoom    : {args.zoom}")
    print(f"   OffsetX : {args.offset_x}")
    print(f"   OffsetY : {args.offset_y}")
    print("")

    for input_path in image_files:
        output_path = output_folder / input_path.name

        if output_path.exists() and not args.overwrite:
            print(f"⏭️  Omitido (ya existe): {output_path.name}")
            continue

        try:
            process_image(
                input_path=input_path,
                output_path=output_path,
                flip=args.flip,
                zoom=args.zoom,
                offset_x=args.offset_x,
                offset_y=args.offset_y,
            )
            processed += 1
            print(f"✅ Procesado: {input_path.name}")
        except Exception as exc:
            failed += 1
            print(f"❌ Error en {input_path.name}: {exc}")

    print("")
    print("📦 Resumen")
    print(f"   Procesadas: {processed}")
    print(f"   Fallidas  : {failed}")

    return 0 if failed == 0 else 2


if __name__ == "__main__":
    raise SystemExit(main())
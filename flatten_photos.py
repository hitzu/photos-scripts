#!/usr/bin/env python3
"""
Script que recorre un path recursivamente, recoge las fotos, las numera del 1 al n
y las mueve a un directorio de salida con nombres secuenciales (1.jpg, 2.jpg, ...).

Uso:
    python scripts/flatten_photos.py <path_entrada> <path_salida>

Ejemplo:
    python scripts/flatten_photos.py ./fotos_raw ./fotos_flat
"""

import argparse
import os
import shutil
from pathlib import Path

EXTENSIONES_FOTO = {".jpg", ".jpeg", ".png", ".gif", ".webp", ".heic", ".bmp"}


def collect_photos(root: Path, exclude: Path | None = None) -> list[Path]:
    """Recorre recursivamente y devuelve las fotos ordenadas por path."""
    fotos: list[Path] = []
    root_res = root.resolve()
    exclude_res = exclude.resolve() if exclude else None

    for dirpath, _, filenames in os.walk(root, topdown=True):
        dirpath_p = Path(dirpath).resolve()
        if exclude_res and dirpath_p == exclude_res:
            continue
        if exclude_res and str(dirpath_p).startswith(str(exclude_res) + os.sep):
            continue
        for f in sorted(filenames):
            p = Path(dirpath) / f
            if p.suffix.lower() in EXTENSIONES_FOTO:
                fotos.append(p.resolve())
    return sorted(fotos, key=lambda x: str(x))


def main():
    parser = argparse.ArgumentParser(
        description="Aplana fotos de subdirectorios a un directorio raíz con nombres 1.jpg, 2.jpg, ..."
    )
    parser.add_argument(
        "path_entrada",
        type=Path,
        help="Directorio raíz con las fotos (ej: path/session_1/, path/session_2/, ...)",
    )
    parser.add_argument(
        "path_salida",
        type=Path,
        help="Directorio de salida donde se crearán 1.jpg, 2.jpg, ...",
    )
    parser.add_argument(
        "-n",
        "--dry-run",
        action="store_true",
        help="Solo mostrar qué se haría, sin mover archivos",
    )
    args = parser.parse_args()

    entrada = args.path_entrada.resolve()
    salida = args.path_salida.resolve()

    if not entrada.is_dir():
        print(f"Error: '{entrada}' no es un directorio.")
        return 1

    # No procesar el dir de salida si está dentro del de entrada
    try:
        salida.resolve().relative_to(entrada.resolve())
        exclude = salida
    except ValueError:
        exclude = None
    fotos = collect_photos(entrada, exclude=exclude)
    if not fotos:
        print(f"No se encontraron fotos en '{entrada}'.")
        return 0

    salida.mkdir(parents=True, exist_ok=True)

    if args.dry_run:
        print("Modo dry-run. Se harían estos movimientos:\n")

    for i, foto in enumerate(fotos, start=1):
        ext = foto.suffix.lower()
        if ext == ".jpeg":
            ext = ".jpg"
        nombre_destino = f"{i}{ext}"
        destino = salida / nombre_destino

        if args.dry_run:
            print(f"  {foto.relative_to(entrada)} -> {nombre_destino}")
        else:
            shutil.move(str(foto), str(destino))
            print(f"Moved: {foto.name} -> {nombre_destino}")

    print(f"\nHecho. {len(fotos)} fotos procesadas.")

    return 0


if __name__ == "__main__":
    exit(main())

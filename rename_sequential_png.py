#!/usr/bin/env python3
"""
Renombra (o copia) los archivos a {start}{ext}, {start+1}{ext}, …
conservando la extensión de cada archivo.
Orden: numérico natural (p. ej. 2 antes que 10 en los trozos numéricos del nombre).

Uso:
  python rename_sequential_png.py /ruta/a/carpeta
  python rename_sequential_png.py /ruta/a/carpeta --output /ruta/salida
  python rename_sequential_png.py /ruta/a/carpeta --start 7
"""

from __future__ import annotations

import argparse
import re
import shutil
import sys
from pathlib import Path


def clave_orden_numerico(path: Path) -> tuple[tuple[int, str | int], ...]:
    """Orden natural: trozos numéricos como int; el (0, texto) vs (1, n) evita comparar str con int."""
    partes = re.split(r"(\d+)", path.name)
    clave: list[tuple[int, str | int]] = []
    for trozo in partes:
        if trozo == "":
            continue
        if trozo.isdigit():
            clave.append((1, int(trozo)))
        else:
            clave.append((0, trozo.casefold()))
    return tuple(clave)


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Renombra archivos a números consecutivos manteniendo la extensión (solo carpeta indicada)."
    )
    parser.add_argument(
        "carpeta",
        type=Path,
        help="Carpeta cuyos archivos se renombrarán (solo nivel superior).",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=None,
        help="Carpeta de salida. Si se omite, renombra en sitio.",
    )
    parser.add_argument(
        "--start",
        type=int,
        default=1,
        metavar="N",
        help="Primer número del nombre (por defecto 1).",
    )
    parser.add_argument(
        "--include-hidden",
        action="store_true",
        help="Incluir archivos cuyo nombre empieza por punto (p. ej. .DS_Store).",
    )
    args = parser.parse_args()

    carpeta = args.carpeta.expanduser().resolve()
    if not carpeta.is_dir():
        print(f"Error: no es una carpeta: {carpeta}", file=sys.stderr)
        sys.exit(1)

    candidatos = [
        p
        for p in carpeta.iterdir()
        if p.is_file()
        and (args.include_hidden or not p.name.startswith("."))
    ]
    archivos = sorted(candidatos, key=clave_orden_numerico)

    if not archivos:
        print("No hay archivos que renombrar.")
        return

    output_dir = args.output.expanduser().resolve() if args.output else None

    if output_dir:
        # Copiar a carpeta de salida con nombres nuevos
        output_dir.mkdir(parents=True, exist_ok=True)
        for i, ruta in enumerate(archivos):
            ext = ruta.suffix
            final = output_dir / f"{args.start + i}{ext}"
            shutil.copy2(str(ruta), str(final))
            print(f"{ruta.name} → {final.name}")
    else:
        # Renombrar en sitio (dos fases para no pisar nombres intermedios)
        temporales: list[Path] = []
        for i, ruta in enumerate(archivos):
            tmp = carpeta / f".__rename_seq_{i}__{ruta.name}"
            ruta.rename(tmp)
            temporales.append(tmp)

        for i, tmp in enumerate(temporales):
            ext = archivos[i].suffix
            final = carpeta / f"{args.start + i}{ext}"
            tmp.rename(final)
            print(f"{archivos[i].name} → {final.name}")

    print(
        f"Listo: {len(archivos)} archivo(s), números {args.start}…{args.start + len(archivos) - 1}."
    )


if __name__ == "__main__":
    main()

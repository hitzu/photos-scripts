#!/usr/bin/env python3
"""
Menú interactivo para las herramientas de procesamiento de fotos.
Ejecutar sin argumentos: python photos.py
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
MEDIA_DIR = SCRIPT_DIR / "media"


def list_media_folders() -> list[str]:
    """Devuelve los nombres de las subcarpetas dentro de media/."""
    if not MEDIA_DIR.is_dir():
        return []
    return sorted(
        p.name for p in MEDIA_DIR.iterdir()
        if p.is_dir() and not p.name.startswith(".")
    )


def ask(text: str, default: str) -> str:
    if default:
        prompt = f"  {text} [{default}]: "
    else:
        prompt = f"  {text}: "
    value = input(prompt).strip()
    return value if value else default


def ask_media_folder(text: str, default: str = "") -> str:
    """Muestra las carpetas disponibles en media/ y pide elegir una."""
    folders = list_media_folders()
    if folders:
        print(f"\n  Carpetas en media/:")
        for i, name in enumerate(folders, 1):
            print(f"    {i}. {name}")
        print()
        value = ask(text + " (nombre o numero)", default)
        # Si escribió un número, convertir al nombre
        if value.isdigit():
            idx = int(value) - 1
            if 0 <= idx < len(folders):
                value = folders[idx]
    else:
        MEDIA_DIR.mkdir(parents=True, exist_ok=True)
        print(f"\n  No hay carpetas en media/. Crea una y mete tus fotos ahi.")
        value = ask(text, default)

    return str(MEDIA_DIR / value)


TOOLS = [
    {
        "name": "Comprimir para WhatsApp",
        "desc": "Comprime y redimensiona fotos a calidad tipo WhatsApp (JPEG, max 1600px)",
        "script": "comprimir_whatsapp.py",
        "prompts": [
            {"arg": "input_folder", "text": "Carpeta con las fotos", "media": True},
            {"arg": "--output", "text": "Carpeta de salida", "media_output": True},
            {"arg": "--quality", "text": "Calidad JPEG 1-95", "default": "82"},
            {"arg": "--max-side", "text": "Tamaño maximo del lado mas largo (px)", "default": "1600"},
        ],
    },
    {
        "name": "Comprimir PNG (transparencia)",
        "desc": "Redimensiona y optimiza PNGs manteniendo transparencia (1.png, 2.png, ...)",
        "script": "comprimir_png.py",
        "prompts": [
            {"arg": "input_folder", "text": "Carpeta con los PNG", "media": True},
            {"arg": "--output", "text": "Carpeta de salida", "media_output": True},
            {"arg": "--compress-level", "text": "Compresion PNG 0-9 (mas alto = mas pequeno)", "default": "6"},
            {"arg": "--max-side", "text": "Tamaño maximo del lado mas largo (px)", "default": "1600"},
        ],
    },
    {
        "name": "Aplanar fotos de subcarpetas",
        "desc": "Recoge fotos de subdirectorios y las numera en una sola carpeta (1.jpg, 2.jpg, ...)",
        "script": "flatten_photos.py",
        "prompts": [
            {"arg": "path_entrada", "text": "Carpeta de entrada", "media": True},
            {"arg": "path_salida", "text": "Carpeta de salida", "media_output": True},
            {"arg": "--dry-run", "text": "Solo simular, sin mover? (s/n)", "default": "n", "flag": True},
        ],
    },
    {
        "name": "Voltear imagenes",
        "desc": "Voltea horizontalmente todas las imagenes de una carpeta",
        "script": "flip_images.py",
        "prompts": [
            {"arg": "folder", "text": "Carpeta con las fotos", "media": True},
            {"arg": "--output", "text": "Carpeta de salida", "media_output": True},
        ],
    },
    {
        "name": "Procesar photobooth (flip + zoom)",
        "desc": "Voltea, aplica zoom/crop y reescala fotos de photobooth",
        "script": "process_photobooth_images.py",
        "prompts": [
            {"arg": "input_folder", "text": "Carpeta de entrada", "media": True},
            {"arg": "output_folder", "text": "Carpeta de salida", "media_output": True},
            {"arg": "--flip", "text": "Voltear horizontalmente? (s/n)", "default": "s", "flag": True},
            {"arg": "--zoom", "text": "Zoom (1.0 = sin recorte)", "default": "1.0"},
            {"arg": "--offset-x", "text": "Desplazamiento horizontal (px)", "default": "0"},
            {"arg": "--offset-y", "text": "Desplazamiento vertical (px)", "default": "0"},
            {"arg": "--overwrite", "text": "Sobrescribir existentes? (s/n)", "default": "n", "flag": True},
        ],
    },
    {
        "name": "Generar QR para imprimir",
        "desc": "Genera un QR de 10x10cm a 300 DPI. Pide URL y opcionalmente un logo",
        "script": "generar_qr_imprimir.py",
        "prompts": [
            {"arg": "URL", "text": "URL para el QR", "default": ""},
            {"arg": "LOGO_PATH", "text": "Ruta al logo central (enter = sin logo)", "default": ""},
            {"arg": "OUTPUT_FILE", "text": "Archivo de salida", "default": "qr_10x10cm.png"},
        ],
        "custom": "qr",
    },
    {
        "name": "Renombrar secuencialmente",
        "desc": "Renombra archivos a numeros consecutivos (1.jpg, 2.png, ...) con orden natural",
        "script": "rename_sequential_png.py",
        "prompts": [
            {"arg": "carpeta", "text": "Carpeta con los archivos", "media": True},
            {"arg": "--output", "text": "Carpeta de salida", "media_output": True},
            {"arg": "--start", "text": "Numero inicial", "default": "1"},
        ],
    },
]


def build_command(tool: dict) -> list[str] | None:
    """Construye el comando a ejecutar basandose en las respuestas del usuario."""

    # Caso especial: QR modifica variables del script, no usa argparse
    if tool.get("custom") == "qr":
        return run_qr(tool)

    cmd = [sys.executable, str(SCRIPT_DIR / tool["script"])]

    positional: list[str] = []
    named: list[str] = []

    # Guardamos la carpeta de entrada elegida para usarla como default de salida
    input_folder_chosen: str = ""

    for p in tool["prompts"]:
        if p.get("media"):
            value = ask_media_folder(p["text"])
            if not input_folder_chosen:
                input_folder_chosen = value
        elif p.get("media_output"):
            # Default: misma carpeta de entrada + _output
            default_output = input_folder_chosen + "_output" if input_folder_chosen else ""
            value = ask(p["text"], default_output)
        elif p.get("flag"):
            value = ask(p["text"], p["default"])
            if value.lower() in ("s", "si", "sí", "y", "yes"):
                named.append(p["arg"])
            continue
        else:
            value = ask(p["text"], p.get("default", ""))

        if p["arg"].startswith("--"):
            if value:
                named.extend([p["arg"], value])
        else:
            if not value:
                print(f"\n  Error: {p['text']} es obligatorio.")
                return None
            positional.append(value)

    cmd.extend(positional)
    cmd.extend(named)
    return cmd


def run_qr(tool: dict) -> list[str] | None:
    """El script de QR usa variables hardcodeadas, asi que importamos y sobreescribimos."""
    url = ask("URL para el QR", "")
    if not url:
        print("\n  Error: la URL es obligatoria.")
        return None
    logo = ask("Ruta al logo central (enter = sin logo)", "")
    output = ask("Archivo de salida", "qr_10x10cm.png")

    code = f'''
import sys
sys.path.insert(0, {str(SCRIPT_DIR)!r})

import generar_qr_imprimir as qr
qr.URL = {url!r}
qr.LOGO_PATH = {logo if logo else None!r}
qr.OUTPUT_FILE = {output!r}
qr.main()
'''
    return [sys.executable, "-c", code]


def show_menu() -> None:
    print()
    print("  Photo Tools")
    print("  " + "=" * 40)
    print()
    for i, tool in enumerate(TOOLS, 1):
        print(f"  {i}. {tool['name']}")
        print(f"     {tool['desc']}")
        print()
    print(f"  0. Salir")
    print()


def main() -> None:
    show_menu()

    try:
        choice = input(f"  Elige una opcion (0-{len(TOOLS)}): ").strip()
    except (KeyboardInterrupt, EOFError):
        print("\n")
        return

    if not choice.isdigit() or int(choice) == 0:
        return

    idx = int(choice) - 1
    if idx < 0 or idx >= len(TOOLS):
        print(f"\n  Opcion no valida: {choice}")
        return

    tool = TOOLS[idx]
    print(f"\n  --- {tool['name']} ---")

    try:
        cmd = build_command(tool)
    except (KeyboardInterrupt, EOFError):
        print("\n  Cancelado.")
        return

    if cmd is None:
        return

    print(f"\n  Ejecutando...\n")
    try:
        subprocess.run(cmd, cwd=str(SCRIPT_DIR))
    except KeyboardInterrupt:
        print("\n  Interrumpido.")


if __name__ == "__main__":
    main()

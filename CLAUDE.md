# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Overview

Collection of standalone Python utility scripts for batch photo/image processing. All scripts are in Spanish (comments, CLI help, variable names). Used for event photography workflows (photobooth post-processing, WhatsApp-ready compression, QR code generation for events).

## Dependencies

All scripts use **Pillow** (`PIL`). One script additionally uses `qrcode`. Install with:

```bash
pip install Pillow qrcode
```

## Scripts

| Script | Purpose | Usage |
|---|---|---|
| `process_photobooth_images.py` | Batch flip, zoom/crop, and resize photobooth images | `python process_photobooth_images.py ./input ./output --flip --zoom 1.08` |
| `comprimir_whatsapp.py` | Compress and resize images to WhatsApp-like quality (JPEG, max 1600px, quality 82) | `python comprimir_whatsapp.py /path/to/folder` |
| `flatten_photos.py` | Recursively collect photos from subdirectories into a flat numbered sequence | `python flatten_photos.py ./source ./dest` |
| `flip_images.py` | Horizontally flip images in-place | `python flip_images.py /path/to/folder` |
| `generar_qr_imprimir.py` | Generate print-ready 10x10cm QR code at 300 DPI (edit URL/config at top of file) | `python generar_qr_imprimir.py` |
| `rename_sequential_png.py` | Rename files sequentially with natural sort order, preserving extensions | `python rename_sequential_png.py /path/to/folder --start 6` |

## Conventions

- Scripts are standalone CLI tools using `argparse` (except `flip_images.py` which uses `sys.argv` and `generar_qr_imprimir.py` which uses hardcoded config variables).
- All scripts handle EXIF orientation correction via `ImageOps.exif_transpose()` where relevant.
- Output directories are created automatically (`mkdir(parents=True, exist_ok=True)`).
- Common input/output directories: `input/`, `output/`, `fotos/`, `fotos_output/`, `fotos_to_resize/`.

#!/usr/bin/env python3
"""
Genera una imagen QR de 10×10 cm lista para imprimir.
Edita las variables de configuración al inicio del archivo.
"""

# ========== CONFIGURACIÓN (editar manualmente) ==========
URL = "https://brillipoint.com/party/b9bde0fa-bbca-4696-9d2a-880a77e6713b"
LOGO_PATH = None  # o "logo.png" para agregar logo central
OUTPUT_FILE = "qr_10x10cm.png"
# ========================================================

import qrcode
from pathlib import Path

from PIL import Image, ImageDraw

# 10 cm × 10 cm a 300 DPI para impresión profesional
CM_TO_INCH = 1 / 2.54
DPI = 300
SIZE_CM = 10
SIZE_PX = int(SIZE_CM * CM_TO_INCH * DPI)  # ~1181 px


def main() -> None:
    qr = qrcode.QRCode(
        version=1,
        error_correction=qrcode.constants.ERROR_CORRECT_H,
        box_size=10,
        border=4,
    )
    qr.add_data(URL)
    qr.make(fit=True)

    img = qr.make_image(fill_color="black", back_color="white")
    img = img.convert("RGB")

    # Redimensionar al tamaño final para impresión
    img = img.resize((SIZE_PX, SIZE_PX), Image.Resampling.LANCZOS)

    if LOGO_PATH:
        logo_path = Path(LOGO_PATH)
        if logo_path.exists():
            logo = Image.open(logo_path)
            logo = logo.convert("RGBA")

            logo_size = SIZE_PX // 4
            logo = logo.resize((logo_size, logo_size), Image.Resampling.LANCZOS)

            # Fondo blanco para que el logo sea legible (no se mezcle con el patrón QR)
            padding = SIZE_PX // 40  # margen alrededor del logo
            bg_size = logo_size + 2 * padding
            pos = ((SIZE_PX - bg_size) // 2, (SIZE_PX - bg_size) // 2)
            logo_pos = (pos[0] + padding, pos[1] + padding)

            img = img.convert("RGBA")
            # Dibujar cuadrado blanco detrás del logo para legibilidad
            draw = ImageDraw.Draw(img)
            draw.rectangle(
                [pos[0], pos[1], pos[0] + bg_size, pos[1] + bg_size],
                fill="white",
                outline="white",
            )
            img.paste(logo, logo_pos, logo)
            img = img.convert("RGB")

    img.save(OUTPUT_FILE, "PNG", dpi=(DPI, DPI))
    print(f"QR guardado: {OUTPUT_FILE} ({SIZE_CM}×{SIZE_CM} cm, {DPI} DPI)")


if __name__ == "__main__":
    main()

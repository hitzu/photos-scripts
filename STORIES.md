# Stories y JPEG para compartir

Una ventana Qt con dos pestañas: adaptar imágenes a Stories y convertir/comprimir
fotos a JPEG para compartir con poco internet. Los scripts existentes y el menú
`photos.py` no cambian.

## Iniciar

Desde la raíz del repositorio, con Python 3.13 instalado:

```bash
python3.13 -m venv .venv-stories
.venv-stories/bin/python -m pip install -r requirements-stories.txt
.venv-stories/bin/python stories.py
```

Las versiones se fijaron a las probadas con Python 3.13 en macOS.
Qt 6.12 requiere macOS 14 o posterior para sus paquetes actuales de macOS.
Solo se instala PySide6-Essentials: no hacen falta WebEngine ni Qt Addons.

## Preparar una Story

1. **Abrir imagen…**: admite JPG, PNG, WebP, BMP y TIFF compatibles con Pillow.
2. **Conservar todo**: muestra la imagen completa, centrada y sin deformar,
   sobre un fondo difuminado. **Llenar** recorta los bordes para cubrir la Story.
3. Arrastrar para ajustar la posición y usar el zoom para ampliar.
   **Restablecer encuadre** vuelve al centro y al 100 % del modo seleccionado.
4. **Guardar copia…**: exporta PNG o JPEG con el encuadre seleccionado.
   Elegir un nombre nuevo: nunca se sobrescriben archivos existentes.

Se aplica la orientación EXIF y se aplana la transparencia sobre gris oscuro.
El zoom puede recortar incluso en el modo «Conservar todo».
Ampliar imágenes pequeñas no recupera detalle. El preview es reducido;
la exportación usa la imagen original a resolución completa.
No hay IA ni procesamiento por lotes. Las imágenes se procesan localmente,
sin enviarlas a un servicio.

## Convertir y comprimir

1. Abrir la pestaña **Convertir y comprimir** y elegir una imagen.
2. El valor inicial es **calidad JPEG 82**, con **lado máximo de 1600 px**.
   Conserva la proporción, no recorta y nunca amplía una imagen pequeña.
   Para mantener una Story de 1080 × 1920, elegir **1920 px** o
   **Resolución original**; esta pestaña no fuerza el formato 9:16.
3. Ajustar la calidad entre 60 y 95. El preview se actualiza al soltar el control.
   **Ver original para comparar** alterna entre el original y el JPEG real.
4. Revisar **Antes / Después** y el porcentaje de reducción. El peso mostrado es
   el de los bytes que se guardarán, no una estimación. Si el JPEG pesa más,
   se muestra **Sin reducción**.
5. **Guardar JPEG…** crea una copia `.jpg` o `.jpeg`. No sobrescribe archivos.

PNG con transparencia se convierte sobre fondo blanco: JPEG no conserva alpha.
Se reutiliza el redimensionado del compresor existente para WhatsApp y se genera
JPEG optimizado y progresivo. Cambiar los ajustes siempre parte del original,
no del JPEG anterior, y no cambia los ajustes de la pestaña Stories.

JPEG tiene pérdida; no equivale a «sin pérdida» ni garantiza un peso específico.
Comparar caras, texto y detalles antes de guardar. Las imágenes pequeñas o ya
optimizadas pueden pesar más al volver a codificarlas. El preview está reducido:
para evaluar detalle fino, abrir el archivo exportado a tamaño real.
La velocidad de descarga también depende de la conexión y del servidor;
esta herramienta únicamente reduce el archivo que luego se publique.

## Comprobar

```bash
QT_QPA_PLATFORM=offscreen .venv-stories/bin/python -m unittest discover -s tests -v
```

Las pruebas usan imágenes temporales e incluyen apertura, encuadre, zoom,
exportación, errores, peso real del JPEG y protección de archivos existentes.

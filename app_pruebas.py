"""Descarga las imágenes de los links del Excel y las guarda livianas en la carpeta "imagenes/".

Uso (una sola vez, en tu computador, con internet):
    pip install pillow requests pandas openpyxl
    python optimizar_imagenes.py

Luego sube la carpeta "imagenes" (con los .jpg) a GitHub junto a app_pruebas.py.
"""
from pathlib import Path

import pandas as pd
import requests
from PIL import Image

XLSX = "Modelo_Datos_Escenarios_INALDE_pruebas.xlsx"
SALIDA = Path("imagenes")
LADO_MAX = 1400          # píxeles del lado mayor (suficiente para pantalla y zoom)
CALIDAD = 80             # calidad JPEG (70-85 es un buen equilibrio)
COLUMNAS = {"Opción 2": "opcion2", "Imagen Propuesta": "propuesta", "Imagen Plano": "plano"}

SALIDA.mkdir(exist_ok=True)
df = pd.read_excel(XLSX, sheet_name="Imagenes").set_index("Escenario")

for esc, fila in df.iterrows():
    for columna, slug in COLUMNAS.items():
        url = fila.get(columna)
        if pd.isna(url):
            continue
        destino = SALIDA / f"esc{esc}_{slug}.jpg"
        try:
            r = requests.get(url, timeout=60, headers={"User-Agent": "Mozilla/5.0"})
            r.raise_for_status()
            tmp = SALIDA / "_tmp"
            tmp.write_bytes(r.content)
            im = Image.open(tmp)
            if im.mode in ("RGBA", "LA", "P"):                  # PNG con transparencia -> fondo blanco
                im = im.convert("RGBA")
                fondo = Image.new("RGB", im.size, (255, 255, 255))
                fondo.paste(im, mask=im.split()[-1])
                im = fondo
            else:
                im = im.convert("RGB")
            im.thumbnail((LADO_MAX, LADO_MAX))
            im.save(destino, "JPEG", quality=CALIDAD, optimize=True, progressive=True)
            print(f"OK  {destino.name:28s} {len(r.content)/1e6:5.1f} MB -> {destino.stat().st_size/1e3:6.0f} KB")
        except Exception as ex:
            print(f"ERROR {destino.name}: {ex}")

(SALIDA / "_tmp").unlink(missing_ok=True)
print("Listo. Sube la carpeta 'imagenes' a GitHub junto a app_pruebas.py")

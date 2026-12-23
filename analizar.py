# -*- coding: utf-8 -*-
"""
FASE 1+2 del organizador de fotos: INVENTARIO y ANÁLISIS. Solo lee.
No mueve, no renombra y no borra NADA. Genera dentro de la carpeta analizada
una carpeta _informe con:
  - inventario.csv      : todos los archivos con fecha, tamaño, hash y tipo
  - duplicadas.csv      : grupos de duplicadas exactas (mismo hash)
  - casi_duplicadas.csv : grupos de fotos casi idénticas (huella perceptual)
  - sospechosas.csv     : borrosas, capturas y posibles memes/documentos
  - laminas/            : láminas de miniaturas de las casi duplicadas y
                          sospechosas, para revisarlas de un vistazo
  - resumen.txt         : totales y espacio que se puede recuperar

Uso:  python analizar.py "C:\\ruta\\a\\la\\carpeta"
Requisitos: Python 3.10+. Con Pillow instalado (pip install pillow) se activan
la huella perceptual, la nitidez y las láminas; sin Pillow el inventario y las
duplicadas exactas funcionan igual.
"""
import csv, hashlib, os, sys, math
from datetime import datetime
from collections import defaultdict

EXT_FOTO = {".jpg", ".jpeg", ".heic", ".heif", ".png", ".tif", ".tiff", ".dng", ".webp"}
EXT_VIDEO = {".mov", ".mp4", ".m4v", ".avi"}
IGNORAR = {"_informe", "_Cuarentena", "Fotos organizadas"}

try:
    from PIL import Image
    HAY_PILLOW = True
    try:
        from pillow_heif import register_heif_opener
        register_heif_opener()  # activa las fotos HEIC del iPhone
    except ImportError:
        pass
except ImportError:
    HAY_PILLOW = False


def sha256(ruta):
    h = hashlib.sha256()
    with open(ruta, "rb") as f:
        for bloque in iter(lambda: f.read(1024 * 1024), b""):
            h.update(bloque)
    return h.hexdigest()


def fecha_exif_jpeg(ruta):
    """Fecha de captura de un JPEG leyendo el EXIF con la librería estándar.
    Devuelve datetime o None."""
    try:
        with open(ruta, "rb") as f:
            datos = f.read(1024 * 1024)
        if datos[:2] != b"\xff\xd8":
            return None
        i = 2
        while i < len(datos) - 1:
            if datos[i] != 0xFF:
                return None
            marcador = datos[i + 1]
            if marcador == 0xDA:
                return None
            longitud = int.from_bytes(datos[i + 2:i + 4], "big")
            segmento = datos[i + 4:i + 2 + longitud]
            if marcador == 0xE1 and segmento[:6] == b"Exif\x00\x00":
                return _fecha_en_tiff(segmento[6:])
            i += 2 + longitud
    except Exception:
        return None
    return None


def _fecha_en_tiff(tiff):
    try:
        orden = "little" if tiff[:2] == b"II" else "big"
        ifd0 = int.from_bytes(tiff[4:8], orden)
        puntero_exif = None
        n = int.from_bytes(tiff[ifd0:ifd0 + 2], orden)
        for k in range(n):
            e = tiff[ifd0 + 2 + k * 12: ifd0 + 2 + (k + 1) * 12]
            if int.from_bytes(e[:2], orden) == 0x8769:
                puntero_exif = int.from_bytes(e[8:12], orden)
        for base in (puntero_exif, ifd0):
            if base is None:
                continue
            n = int.from_bytes(tiff[base:base + 2], orden)
            for k in range(n):
                e = tiff[base + 2 + k * 12: base + 2 + (k + 1) * 12]
                if int.from_bytes(e[:2], orden) in (0x9003, 0x0132):
                    cuenta = int.from_bytes(e[4:8], orden)
                    crudo = e[8:12] if cuenta <= 4 else tiff[int.from_bytes(e[8:12], orden):][:cuenta]
                    texto = crudo.split(b"\x00")[0].decode("ascii", "ignore")
                    return datetime.strptime(texto, "%Y:%m:%d %H:%M:%S")
    except Exception:
        return None
    return None


def huella_perceptual(ruta):
    """dHash de 64 bits: fotos casi idénticas dan huellas casi iguales."""
    try:
        with Image.open(ruta) as im:
            im = im.convert("L").resize((9, 8))
            px = list(im.getdata())
        bits = 0
        for fila in range(8):
            for col in range(8):
                bits = (bits << 1) | (1 if px[fila * 9 + col] > px[fila * 9 + col + 1] else 0)
        return bits
    except Exception:
        return None


def nitidez(ruta):
    """Varianza del laplaciano aproximada: valores bajos = foto borrosa.
    Se redimensiona conservando el aspecto (lado largo 384) para no
    penalizar retratos ni fotos con zonas lisas."""
    try:
        with Image.open(ruta) as im:
            im = im.convert("L")
            im.thumbnail((384, 384))
            w, h = im.size
            px = list(im.getdata())
        vals = []
        for y in range(1, h - 1):
            for x in range(1, w - 1):
                c = px[y * w + x]
                vals.append(4 * c - px[y * w + x - 1] - px[y * w + x + 1]
                            - px[(y - 1) * w + x] - px[(y + 1) * w + x])
        media = sum(vals) / len(vals)
        return sum((v - media) ** 2 for v in vals) / len(vals)
    except Exception:
        return None


def main():
    if len(sys.argv) < 2:
        print("Uso: python analizar.py \"C:\\ruta\\a\\la\\carpeta\"")
        return 1
    raiz = os.path.abspath(sys.argv[1])
    informe = os.path.join(raiz, "_informe")
    os.makedirs(os.path.join(informe, "laminas"), exist_ok=True)

    archivos = []
    for carpeta, subcarpetas, nombres in os.walk(raiz):
        subcarpetas[:] = [c for c in subcarpetas if c not in IGNORAR]
        for nombre in nombres:
            ruta = os.path.join(carpeta, nombre)
            ext = os.path.splitext(nombre)[1].lower()
            tipo = "foto" if ext in EXT_FOTO else "video" if ext in EXT_VIDEO else "otro"
            if tipo == "otro":
                continue
            tam = os.path.getsize(ruta)
            fecha = fecha_exif_jpeg(ruta) if ext in (".jpg", ".jpeg") else None
            if fecha is None:
                fecha = datetime.fromtimestamp(os.path.getmtime(ruta))
            archivos.append({
                "ruta": ruta, "relativa": os.path.relpath(ruta, raiz),
                "nombre": nombre, "tipo": tipo, "tam": tam,
                "fecha": fecha, "hash": sha256(ruta),
            })
            print(f"[{len(archivos)}] {nombre}", flush=True)

    with open(os.path.join(informe, "inventario.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["relativa", "tipo", "fecha", "tam_mb", "hash"])
        for a in archivos:
            w.writerow([a["relativa"], a["tipo"], a["fecha"].strftime("%Y-%m-%d %H:%M:%S"),
                        f"{a['tam'] / 1048576:.2f}", a["hash"]])

    # Duplicadas exactas
    por_hash = defaultdict(list)
    for a in archivos:
        por_hash[a["hash"]].append(a)
    grupos_dup = [g for g in por_hash.values() if len(g) > 1]
    recuperable = 0
    with open(os.path.join(informe, "duplicadas.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["grupo", "relativa", "tam_mb", "accion_propuesta"])
        for i, g in enumerate(sorted(grupos_dup, key=lambda g: -len(g)), 1):
            g.sort(key=lambda a: a["relativa"])
            for j, a in enumerate(g):
                w.writerow([i, a["relativa"], f"{a['tam'] / 1048576:.2f}",
                            "conservar" if j == 0 else "cuarentena"])
                if j > 0:
                    recuperable += a["tam"]

    # Casi duplicadas y sospechosas (requieren Pillow y formato decodificable)
    casi, sospechosas = [], []
    if HAY_PILLOW:
        huellas = []
        for a in archivos:
            if a["tipo"] != "foto":
                continue
            h = huella_perceptual(a["ruta"])
            if h is not None:
                huellas.append((h, a))
            nombre = a["nombre"].lower()
            n = nitidez(a["ruta"])
            motivos = []
            if n is not None and n < 18:
                motivos.append(f"posible_borrosa(nitidez={n:.0f})")
            if nombre.startswith("img_") and a["ruta"].lower().endswith(".png"):
                motivos.append("posible_captura")
            if "screenshot" in nombre or "captura" in nombre:
                motivos.append("captura")
            if motivos:
                sospechosas.append((a, ";".join(motivos)))
        usadas = set()
        for i, (h1, a1) in enumerate(huellas):
            if id(a1) in usadas:
                continue
            grupo = [a1]
            for h2, a2 in huellas[i + 1:]:
                if bin(h1 ^ h2).count("1") <= 5:
                    grupo.append(a2)
                    usadas.add(id(a2))
            if len(grupo) > 1:
                usadas.add(id(a1))
                casi.append(grupo)
    with open(os.path.join(informe, "casi_duplicadas.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["grupo", "relativa", "fecha", "tam_mb"])
        for i, g in enumerate(casi, 1):
            for a in sorted(g, key=lambda a: -a["tam"]):
                w.writerow([i, a["relativa"], a["fecha"].strftime("%Y-%m-%d %H:%M:%S"),
                            f"{a['tam'] / 1048576:.2f}"])
    with open(os.path.join(informe, "sospechosas.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["relativa", "motivos"])
        for a, m in sospechosas:
            w.writerow([a["relativa"], m])

    # Láminas de miniaturas para revisión visual rápida
    if HAY_PILLOW:
        def lamina(grupos_o_items, nombre_pdf, por_hoja=30):
            rutas = []
            for item in grupos_o_items:
                if isinstance(item, list):
                    rutas.extend(x["ruta"] for x in item)
                else:
                    rutas.append(item[0]["ruta"])
            rutas = rutas[:300]
            if not rutas:
                return
            cols, filas = 5, 6
            hoja = Image.new("RGB", (cols * 220, filas * 240), "white")
            for idx, r in enumerate(rutas):
                if idx and idx % por_hoja == 0:
                    hoja.save(os.path.join(informe, "laminas",
                              f"{nombre_pdf}_{idx // por_hoja}.jpg"), quality=80)
                    hoja = Image.new("RGB", (cols * 220, filas * 240), "white")
                try:
                    with Image.open(r) as im:
                        im.thumbnail((210, 210))
                        x = (idx % cols) * 220 + 5
                        y = ((idx // cols) % filas) * 240 + 5
                        hoja.paste(im.convert("RGB"), (x, y))
                except Exception:
                    pass
            hoja.save(os.path.join(informe, "laminas", f"{nombre_pdf}_final.jpg"), quality=80)
        lamina(casi, "casi_duplicadas")
        lamina(sospechosas, "sospechosas")

    total_gb = sum(a["tam"] for a in archivos) / 1073741824
    with open(os.path.join(informe, "resumen.txt"), "w", encoding="utf-8") as f:
        f.write(f"Archivos analizados: {len(archivos)}\n")
        f.write(f"Tamaño total: {total_gb:.2f} GB\n")
        f.write(f"Grupos de duplicadas exactas: {len(grupos_dup)} "
                f"(recuperables {recuperable / 1073741824:.2f} GB)\n")
        f.write(f"Grupos de casi duplicadas: {len(casi)}\n")
        f.write(f"Sospechosas (borrosas/capturas): {len(sospechosas)}\n")
        f.write("Pillow activo: " + ("sí" if HAY_PILLOW else "no (instala: pip install pillow)") + "\n")
    print(open(os.path.join(informe, "resumen.txt"), encoding="utf-8").read())
    print("Informe en:", informe)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

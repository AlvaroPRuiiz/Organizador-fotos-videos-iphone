# -*- coding: utf-8 -*-
"""
FASE 3 del organizador de fotos: APLICAR ÓRDENES. Solo actúa sobre la COPIA
de trabajo, nunca sobre el iPhone.

Lee _informe/ordenes.csv con columnas:
  relativa,accion,destino
  - accion = organizar   -> mueve el archivo a  Fotos organizadas/<destino>
  - accion = cuarentena  -> mueve el archivo a  _Cuarentena/<destino o .>
  - accion = conservar   -> no toca nada

Por defecto funciona en SIMULACIÓN (no mueve nada) y escribe _informe/
registro_aplicar.txt con todo lo que haría. Para ejecutar de verdad:
  python aplicar.py "C:\\ruta" --real

Uso:  python aplicar.py "C:\\ruta\\a\\la\\carpeta" [--real]
"""
import csv, os, shutil, sys

def main():
    if len(sys.argv) < 2:
        print('Uso: python aplicar.py "C:\\ruta" [--real]')
        return 1
    raiz = os.path.abspath(sys.argv[1])
    real = "--real" in sys.argv
    ordenes = os.path.join(raiz, "_informe", "ordenes.csv")
    if not os.path.exists(ordenes):
        print("No existe _informe/ordenes.csv. Primero analizar y preparar órdenes.")
        return 1
    log = []
    movidos = 0
    with open(ordenes, encoding="utf-8") as f:
        for fila in csv.DictReader(f):
            rel, accion = fila["relativa"], fila["accion"].strip().lower()
            destino = (fila.get("destino") or "").strip()
            origen = os.path.join(raiz, rel)
            if accion == "conservar" or not os.path.exists(origen):
                continue
            if accion == "organizar":
                base = os.path.join(raiz, "Fotos organizadas", destino)
            elif accion == "cuarentena":
                base = os.path.join(raiz, "_Cuarentena", destino)
            else:
                continue
            os.makedirs(base, exist_ok=True)
            final = os.path.join(base, os.path.basename(origen))
            # Si el destino ya existe, no sobrescribir jamás: sufijo _2, _3...
            n = 2
            nombre, ext = os.path.splitext(final)
            while os.path.exists(final):
                final = f"{nombre}_{n}{ext}"
                n += 1
            log.append(f"{'MOVER' if real else 'SIMULADO'}: {rel} -> {os.path.relpath(final, raiz)}")
            if real:
                shutil.move(origen, final)
            movidos += 1
    with open(os.path.join(raiz, "_informe", "registro_aplicar.txt"), "w", encoding="utf-8") as f:
        f.write("\n".join(log))
    print(f"{'Movidos' if real else 'Se moverían'}: {movidos}. Detalle en _informe/registro_aplicar.txt")
    if not real:
        print("Esto fue una SIMULACIÓN. Revisa el registro y repite con --real para aplicar.")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())

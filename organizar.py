# -*- coding: utf-8 -*-
"""
TODO EN UNO: analiza la carpeta, genera la página de revisión y la abre.

Uso:  python organizar.py "C:\\ruta\\a\\la\\carpeta"
Si no se pasa carpeta, la pide por teclado (puedes arrastrarla a la ventana).

Usa el MISMO intérprete de Python con el que se lanza este script para las
fases de análisis y revisión, así Pillow (si está en este intérprete) se
aprovecha en todo el proceso. Al terminar abre _informe\\revision.html en
el navegador por defecto.
"""
import os, subprocess, sys, webbrowser

AQUI = os.path.dirname(os.path.abspath(__file__))


def main():
    if len(sys.argv) >= 2:
        carpeta = sys.argv[1].strip().strip('"')
    else:
        carpeta = input("Arrastra aquí la carpeta con la copia de tus fotos y pulsa Enter: ").strip().strip('"')
    carpeta = os.path.abspath(carpeta)
    if not os.path.isdir(carpeta):
        print(f"No existe la carpeta: {carpeta}")
        return 1

    try:
        import PIL  # noqa: F401
    except ImportError:
        print("AVISO: Pillow no está instalado en ESTE Python.")
        print("Instálalo con:  pip install pillow")
        print("y vuelve a lanzar este mismo comando. Sin Pillow no se detectan")
        print("las casi duplicadas ni las borrosas.")
        return 1

    for fase in ("analizar.py", "revisar.py"):
        print(f"\n===== {fase} =====", flush=True)
        r = subprocess.run([sys.executable, os.path.join(AQUI, fase), carpeta])
        if r.returncode != 0:
            print(f"La fase {fase} terminó con errores (código {r.returncode}). Revisa los mensajes de arriba.")
            return r.returncode

    html = os.path.join(carpeta, "_informe", "revision.html")
    if os.path.isfile(html):
        print(f"\nAbriendo la revisión en tu navegador: {html}")
        webbrowser.open("file:///" + html.replace(os.sep, "/"))
    else:
        print(f"\nNo se encontró la página de revisión en {html}")
        return 1
    print("\nListo. Revisa las fotos en el navegador y pulsa «Exportar órdenes» al terminar.")
    return 0


if __name__ == "__main__":
    sys.exit(main())

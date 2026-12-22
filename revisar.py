# -*- coding: utf-8 -*-
"""
FASE 2 del organizador de fotos: INTERFAZ VISUAL DE REVISIÓN.

Lee los CSV de _informe (generados por analizar.py) y crea una página local
_informe/revision.html que se abre en el navegador, sin internet y sin subir
nada a ningún sitio. En ella se ve de un vistazo:

  - VERDE  : fotos que nos QUEDAMOS
  - ROJO   : fotos propuestas para BORRAR (irán a _Cuarentena, nunca se
             borran directamente)
  - AMARILLO: dudosas, pendientes de decidir

Cada foto es una miniatura generada en local. Pulsando sobre una foto se
cambia su decisión (quedarse -> borrar -> dudosa). Hay filtros por grupo
(duplicadas, casi duplicadas, borrosas, capturas, resto), buscador y contadores
con los GB de cada columna. Al terminar, el botón "Exportar órdenes" descarga
ordenes.csv, que es el archivo que aplicar.py usa en la fase 3.

Uso:  python revisar.py "C:\\ruta\\a\\la\\carpeta"
Requiere Pillow para las miniaturas (pip install pillow). Sin Pillow genera
la interfaz con los nombres de archivo en vez de miniaturas.
"""
import csv, os, sys, json, html

try:
    from PIL import Image
    HAY_PILLOW = True
except ImportError:
    HAY_PILLOW = False

PLANTILLA = """<!DOCTYPE html>
<html lang="es"><head><meta charset="utf-8">
<title>Revisión de fotos — qué se queda y qué se borra</title>
<style>
 body{font-family:system-ui,Segoe UI,Arial,sans-serif;margin:0;background:#111;color:#eee}
 header{position:sticky;top:0;background:#1c1c1c;padding:12px 16px;z-index:5;border-bottom:1px solid #333}
 h1{font-size:18px;margin:0 0 8px}
 .contadores{display:flex;gap:10px;flex-wrap:wrap;margin:8px 0}
 .chip{padding:6px 12px;border-radius:999px;font-weight:600}
 .q{background:#14532d}.b{background:#7f1d1d}.d{background:#713f12}
 button,input,select{background:#262626;color:#eee;border:1px solid #444;border-radius:8px;padding:7px 10px}
 button{cursor:pointer} button:hover{background:#333}
 .grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(170px,1fr));gap:10px;padding:14px}
 .card{background:#1c1c1c;border:3px solid #444;border-radius:10px;overflow:hidden;cursor:pointer}
 .card img{width:100%;height:150px;object-fit:cover;display:block;background:#000}
 .card .sinimg{height:150px;display:flex;align-items:center;justify-content:center;color:#888;font-size:12px;padding:6px;text-align:center}
 .card .meta{padding:6px 8px;font-size:11px;color:#bbb;word-break:break-all}
 .card.quedarse{border-color:#22c55e}.card.borrar{border-color:#ef4444}.card.dudosa{border-color:#eab308}
 .badge{font-size:10px;padding:2px 6px;border-radius:6px;background:#333;color:#ddd}
 footer{padding:16px;color:#999;font-size:13px}
</style></head><body>
<header>
 <h1>Revisión de fotos: verde = se queda · rojo = se borra (cuarentena) · amarillo = dudosa</h1>
 <div>
  <select id="filtro"><option value="">Todos los grupos</option></select>
  <input id="busca" placeholder="Buscar por nombre..." size="28">
  <button onclick="exportar()">Exportar órdenes (ordenes.csv)</button>
 </div>
 <div class="contadores">
  <span class="chip q" id="cq"></span><span class="chip b" id="cb"></span><span class="chip d" id="cd"></span>
 </div>
 <div style="font-size:13px;color:#aaa">Pulsa una foto para cambiar su decisión. Nada se mueve ni se borra desde aquí: esto solo genera el archivo de órdenes.</div>
</header>
<div class="grid" id="grid"></div>
<footer>Interfaz local generada por revisar.py. Las fotos originales no salen de este ordenador.</footer>
<script>
const DATOS = __DATOS__;
const ESTADOS = ["quedarse","borrar","dudosa"];
const grid = document.getElementById("grid");
const grupos = [...new Set(DATOS.map(d=>d.grupo))];
const sel = document.getElementById("filtro");
grupos.forEach(g=>{const o=document.createElement("option");o.value=g;o.textContent=g;sel.appendChild(o);});
function fmtMB(mb){return mb>=1024?(mb/1024).toFixed(2)+" GB":mb.toFixed(1)+" MB";}
function pintar(){
  const f=sel.value, q=document.getElementById("busca").value.toLowerCase();
  grid.innerHTML="";
  let c={quedarse:[0,0],borrar:[0,0],dudosa:[0,0]};
  DATOS.forEach((d,i)=>{
    c[d.estado][0]++; c[d.estado][1]+=d.mb;
    if(f && d.grupo!==f) return;
    if(q && !d.relativa.toLowerCase().includes(q)) return;
    const div=document.createElement("div");
    div.className="card "+d.estado;
    div.innerHTML=(d.thumb?`<img loading="lazy" src="${d.thumb}">`:`<div class="sinimg">${d.relativa}</div>`)+
      `<div class="meta"><span class="badge">${d.grupo}</span> ${d.motivo||""}<br>${d.relativa}<br>${d.fecha} · ${fmtMB(d.mb)} · <b>${d.estado.toUpperCase()}</b></div>`;
    div.onclick=()=>{d.estado=ESTADOS[(ESTADOS.indexOf(d.estado)+1)%3]; pintar();};
    grid.appendChild(div);
  });
  document.getElementById("cq").textContent="SE QUEDA: "+c.quedarse[0]+" · "+fmtMB(c.quedarse[1]);
  document.getElementById("cb").textContent="SE BORRA: "+c.borrar[0]+" · "+fmtMB(c.borrar[1]);
  document.getElementById("cd").textContent="DUDOSAS: "+c.dudosa[0]+" · "+fmtMB(c.dudosa[1]);
}
sel.onchange=pintar; document.getElementById("busca").oninput=pintar;
function exportar(){
  let csv="relativa,accion,destino\\n";
  DATOS.forEach(d=>{
    if(d.estado==="quedarse") csv+=`"${d.relativa}",conservar,\\n`;
    else if(d.estado==="borrar") csv+=`"${d.relativa}",cuarentena,\\n`;
    else csv+=`"${d.relativa}",conservar,_Dudosas\\n`;
  });
  const a=document.createElement("a");
  a.href=URL.createObjectURL(new Blob([csv],{type:"text/csv"}));
  a.download="ordenes.csv"; a.click();
}
pintar();
</script></body></html>"""


def leer_csv(ruta):
    if not os.path.exists(ruta):
        return []
    with open(ruta, encoding="utf-8") as f:
        return list(csv.DictReader(f))


def main():
    if len(sys.argv) < 2:
        print('Uso: python revisar.py "C:\\ruta\\a\\la\\carpeta"')
        return 1
    raiz = os.path.abspath(sys.argv[1])
    informe = os.path.join(raiz, "_informe")
    inventario = leer_csv(os.path.join(informe, "inventario.csv"))
    if not inventario:
        print("Primero ejecuta analizar.py: falta _informe/inventario.csv")
        return 1

    # Decisión propuesta por defecto para cada archivo
    prop = {}   # relativa -> (grupo, estado, motivo)
    for fila in leer_csv(os.path.join(informe, "duplicadas.csv")):
        prop[fila["relativa"]] = ("Duplicadas exactas",
                                  "quedarse" if fila["accion_propuesta"] == "conservar" else "borrar",
                                  "duplicada exacta")
    for fila in leer_csv(os.path.join(informe, "casi_duplicadas.csv")):
        if fila["relativa"] not in prop:
            prop[fila["relativa"]] = ("Casi duplicadas", "dudosa", "casi duplicada: revisar el grupo")
    for fila in leer_csv(os.path.join(informe, "sospechosas.csv")):
        if fila["relativa"] not in prop:
            prop[fila["relativa"]] = ("Sospechosas", "dudosa", fila["motivos"])

    thumbs = os.path.join(informe, "thumbs")
    os.makedirs(thumbs, exist_ok=True)
    datos = []
    for i, fila in enumerate(inventario):
        rel = fila["relativa"]
        grupo, estado, motivo = prop.get(rel, ("Resto", "quedarse", ""))
        thumb = ""
        if HAY_PILLOW and fila["tipo"] == "foto":
            destino = os.path.join(thumbs, f"t{i}.jpg")
            if not os.path.exists(destino):
                try:
                    with Image.open(os.path.join(raiz, rel)) as im:
                        im.thumbnail((340, 300))
                        im.convert("RGB").save(destino, quality=75)
                except Exception:
                    destino = None
            if destino:
                thumb = "thumbs/" + os.path.basename(destino)
        datos.append({"relativa": rel, "fecha": fila["fecha"][:10],
                      "mb": float(fila["tam_mb"]), "grupo": grupo,
                      "estado": estado, "motivo": motivo, "thumb": thumb})

    pagina = PLANTILLA.replace("__DATOS__", json.dumps(datos, ensure_ascii=False))
    salida = os.path.join(informe, "revision.html")
    with open(salida, "w", encoding="utf-8") as f:
        f.write(pagina)
    print("Interfaz creada:", salida)
    print("Ábrela con doble clic en el navegador. Todo es local, sin internet.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

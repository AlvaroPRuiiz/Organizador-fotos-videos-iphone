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

Los grupos de duplicadas exactas y casi duplicadas se muestran como una
comparación lado a lado: la copia principal aparece destacada con la
etiqueta «SE QUEDA» y las demás, al lado, con «SE BORRA». Al pulsar otra
copia del grupo, esa pasa a ser la principal que se queda y la anterior
pasa a borrarse. En las casi duplicadas también se puede marcar una copia
adicional con «Quedarse también» cuando se quieran conservar dos versiones.

Las fotos fuera de grupo siguen funcionando como antes: pulsando sobre una
foto se cambia su decisión (quedarse -> borrar -> dudosa). Hay filtros por
grupo, buscador y contadores que se actualizan en vivo. Al terminar, el
botón "Exportar órdenes" descarga ordenes.csv, con el mismo formato de
siempre (relativa,accion,destino), que es el archivo que aplicar.py usa en
la fase 3.

Uso:  python revisar.py "C:\\ruta\\a\\la\\carpeta"
Requiere Pillow para las miniaturas (pip install pillow). Sin Pillow genera
la interfaz con los nombres de archivo en vez de miniaturas.
"""
import csv, os, sys, json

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
 button:disabled{cursor:default;opacity:.75}
 .ayuda{font-size:13px;color:#aaa;max-width:1100px;line-height:1.45}
 #contenido{padding:14px}
 .grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(170px,1fr));gap:10px}
 .card{background:#1c1c1c;border:3px solid #444;border-radius:10px;overflow:hidden;cursor:pointer}
 .card img{width:100%;height:190px;object-fit:contain;display:block;background:#000}
 .card .sinimg{height:150px;display:flex;align-items:center;justify-content:center;color:#888;font-size:12px;padding:6px;text-align:center;box-sizing:border-box}
 .card .meta{padding:7px 8px;font-size:11px;color:#bbb;word-break:break-all;line-height:1.45}
 .card.quedarse{border-color:#22c55e}.card.borrar{border-color:#ef4444}.card.dudosa{border-color:#eab308}
 .badge{display:inline-block;font-size:10px;padding:2px 6px;border-radius:6px;background:#333;color:#ddd}
 .estado{display:inline-block;font-size:11px;padding:3px 7px;border-radius:6px;color:white;font-weight:800;letter-spacing:.02em}
 .estado.quedarse{background:#15803d}.estado.borrar{background:#b91c1c}.estado.dudosa{background:#a16207}
 .grupo{background:#181818;border:1px solid #444;border-radius:14px;overflow:hidden;margin:0 0 16px}
 .grupo-cabecera{background:#222;padding:11px 14px;border-bottom:1px solid #383838}
 .grupo-cabecera h2{font-size:16px;margin:0 0 3px}
 .grupo-cabecera p{font-size:12.5px;color:#aaa;margin:0;line-height:1.4}
 .grupo-fotos{display:flex;gap:12px;padding:12px;align-items:stretch;overflow-x:auto}
 .grupo-fotos .card{flex:1 1 215px;min-width:205px}
 .grupo-fotos .card img{height:175px}
 .grupo-fotos .card .sinimg{height:175px}
 .grupo-fotos .card.principal{flex:1.7 1 340px;min-width:315px;border-width:4px;box-shadow:0 0 0 2px #14532d,0 8px 24px rgba(0,0,0,.35)}
 .grupo-fotos .card.principal img{height:300px}
 .grupo-fotos .card.principal .sinimg{height:255px}
 .grupo-fotos .card.principal .meta{font-size:12px}
 .acciones{padding:0 8px 9px;display:grid;gap:6px}
 .acciones button{width:100%;font-weight:700}
 .principal-nota{padding:0 8px 9px;color:#bbf7d0;font-size:12px;font-weight:700}
 .seccion-suelta{font-size:16px;margin:18px 0 10px}
 footer{padding:16px;color:#999;font-size:13px}
 @media(max-width:700px){.grupo-fotos{flex-direction:column;overflow-x:visible}.grupo-fotos .card,.grupo-fotos .card.principal{min-width:0;flex:auto}.grupo-fotos .card.principal img{height:220px}}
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
 <div class="ayuda">En cada grupo de duplicadas, pulsa la copia que prefieras: pasará a ser la destacada que <b>SE QUEDA</b> y la anterior pasará a <b>SE BORRA</b>. En las casi duplicadas puedes conservar otra versión con «Quedarse también». Nada se mueve ni se borra desde aquí: esto solo genera el archivo de órdenes.</div>
</header>
<main id="contenido"></main>
<footer>Interfaz local generada por revisar.py. Las fotos originales no salen de este ordenador.</footer>
<script>
const DATOS = __DATOS__;
const ESTADOS = ["quedarse","borrar","dudosa"];
const contenido = document.getElementById("contenido");
const gruposDatos = new Map();
DATOS.forEach(d=>{
  if(!d.grupo_id) return;
  if(!gruposDatos.has(d.grupo_id)) gruposDatos.set(d.grupo_id, []);
  gruposDatos.get(d.grupo_id).push(d);
});
const grupos = [...new Set(DATOS.map(d=>d.grupo))];
const sel = document.getElementById("filtro");
grupos.forEach(g=>{const o=document.createElement("option");o.value=g;o.textContent=g;sel.appendChild(o);});
function fmtMB(mb){return mb>=1024?(mb/1024).toFixed(2)+" GB":mb.toFixed(1)+" MB";}
function etiqueta(d){
  if(d.rol==="principal") return "✓ SE QUEDA · PRINCIPAL";
  if(d.rol==="tambien") return "✓ SE QUEDA TAMBIÉN";
  if(d.estado==="quedarse") return "✓ SE QUEDA";
  if(d.estado==="borrar") return "✕ SE BORRA";
  return "? DUDOSA";
}
function elegirPrincipal(d){
  const miembros = gruposDatos.get(d.grupo_id) || [];
  miembros.forEach(x=>{
    if(x===d){ x.estado="quedarse"; x.rol="principal"; }
    else if(x.rol==="principal"){ x.estado="borrar"; x.rol=""; }
  });
}
function alternarTambien(d){
  if(d.rol==="principal") return;
  if(d.rol==="tambien"){ d.estado="borrar"; d.rol=""; }
  else { d.estado="quedarse"; d.rol="tambien"; }
}
function crearTarjeta(d,enGrupo=false){
  const div=document.createElement("div");
  div.className="card "+d.estado+(d.rol==="principal"?" principal":"");
  const imagen=d.thumb?`<a href="../${encodeURI(d.relativa)}" target="_blank" title="Ver la foto completa a tamaño real"><img loading="lazy" src="${d.thumb}"></a>`:`<a href="../${encodeURI(d.relativa)}" target="_blank" title="Abrir el archivo original"><div class="sinimg">${d.relativa}<br><br>Sin miniatura (vídeo o HEIC sin decodificar): pulsa para abrir el original</div></a>`;
  div.innerHTML=imagen+`<div class="meta"><span class="badge">${d.grupo}</span> ${d.motivo||""}<br><span class="estado ${d.estado}">${etiqueta(d)}</span><br>${d.relativa}<br>${d.fecha} · ${fmtMB(d.mb)}</div>`;
  div.onclick=()=>{
    if(enGrupo) elegirPrincipal(d);
    else d.estado=ESTADOS[(ESTADOS.indexOf(d.estado)+1)%3];
    pintar();
  };
  if(enGrupo){
    const acciones=document.createElement("div");
    if(d.rol==="principal"){
      acciones.className="principal-nota";
      acciones.textContent="Esta es la copia elegida del grupo.";
    } else {
      acciones.className="acciones";
      const elegir=document.createElement("button");
      elegir.type="button";
      elegir.textContent="Elegir esta como la que se queda";
      elegir.onclick=(e)=>{e.stopPropagation(); elegirPrincipal(d); pintar();};
      acciones.appendChild(elegir);
      if(d.grupo_tipo==="casi"){
        const tambien=document.createElement("button");
        tambien.type="button";
        tambien.textContent=d.rol==="tambien"?"Quitar «también»":"Quedarse también";
        tambien.onclick=(e)=>{e.stopPropagation(); alternarTambien(d); pintar();};
        acciones.appendChild(tambien);
      }
    }
    div.appendChild(acciones);
  }
  return div;
}
function ordenarGrupo(miembros){
  const rango=d=>d.rol==="principal"?0:(d.rol==="tambien"?1:(d.estado==="quedarse"?2:3));
  return [...miembros].sort((a,b)=>rango(a)-rango(b));
}
function grupoVisible(miembros,f,q){
  if(f && miembros[0].grupo!==f) return false;
  if(!q) return true;
  return miembros.some(d=>d.relativa.toLowerCase().includes(q));
}
function pintar(){
  const f=sel.value, q=document.getElementById("busca").value.toLowerCase();
  contenido.innerHTML="";
  let c={quedarse:[0,0],borrar:[0,0],dudosa:[0,0]};
  DATOS.forEach(d=>{ c[d.estado][0]++; c[d.estado][1]+=d.mb; });

  gruposDatos.forEach(miembros=>{
    if(!grupoVisible(miembros,f,q)) return;
    const primero=miembros[0];
    const seccion=document.createElement("section");
    seccion.className="grupo";
    const cab=document.createElement("div");
    cab.className="grupo-cabecera";
    cab.innerHTML=`<h2>${primero.grupo} · Grupo ${primero.grupo_num}</h2><p>Compara las copias lado a lado. La grande y verde es la que se queda; las demás se borran en su lugar. Pulsa otra copia si sales mejor en ella o prefieres esa versión.</p>`;
    const fila=document.createElement("div");
    fila.className="grupo-fotos";
    ordenarGrupo(miembros).forEach(d=>fila.appendChild(crearTarjeta(d,true)));
    seccion.appendChild(cab); seccion.appendChild(fila); contenido.appendChild(seccion);
  });

  const sueltas=DATOS.filter(d=>{
    if(d.grupo_id) return false;
    if(f && d.grupo!==f) return false;
    if(q && !d.relativa.toLowerCase().includes(q)) return false;
    return true;
  });
  if(sueltas.length){
    const titulo=document.createElement("h2");
    titulo.className="seccion-suelta";
    titulo.textContent="Fotos fuera de grupo";
    const rejilla=document.createElement("div");
    rejilla.className="grid";
    sueltas.forEach(d=>rejilla.appendChild(crearTarjeta(d,false)));
    contenido.appendChild(titulo); contenido.appendChild(rejilla);
  }
  if(!contenido.children.length) contenido.innerHTML="<p>No hay fotos que coincidan con el filtro o la búsqueda.</p>";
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


def agrupar_filas(filas):
    """Agrupa filas de un CSV conservando el orden de aparición."""
    grupos = []
    indice = {}
    for fila in filas:
        numero = (fila.get("grupo") or "1").strip() or "1"
        if numero not in indice:
            indice[numero] = []
            grupos.append((numero, indice[numero]))
        indice[numero].append(fila)
    return grupos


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

    # Cada foto solo puede aparecer en un grupo visible. Las duplicadas
    # exactas tienen prioridad; después se aceptan grupos de casi duplicadas
    # con al menos dos fotos aún no asignadas. Así, si el análisis detectó
    # grupos solapados, la interfaz sigue mostrando una decisión por foto.
    info_grupo = {}  # relativa -> datos del grupo visible
    asignadas = set()

    def aceptar_grupo(tipo, etiqueta, numero, filas, resolver):
        disponibles = []
        vistas = set()
        for fila in filas:
            rel = fila["relativa"]
            if rel not in asignadas and rel not in vistas:
                disponibles.append((rel, fila))
                vistas.add(rel)
        if len(disponibles) < 2:
            return
        grupo_id = f"{tipo}-{numero}"
        for posicion, (rel, fila) in enumerate(disponibles):
            estado, motivo, principal = resolver(posicion, fila)
            info_grupo[rel] = {
                "grupo": etiqueta,
                "estado": estado,
                "motivo": motivo,
                "grupo_id": grupo_id,
                "grupo_tipo": tipo,
                "grupo_num": numero,
                "principal": principal,
            }
            asignadas.add(rel)

    def resolver_exacta(posicion, fila):
        conservar = fila.get("accion_propuesta") == "conservar"
        return ("quedarse" if conservar else "borrar",
                "duplicada exacta", conservar)

    for numero, filas in agrupar_filas(leer_csv(os.path.join(informe, "duplicadas.csv"))):
        aceptar_grupo("exacta", "Duplicadas exactas", numero, filas, resolver_exacta)

    def resolver_casi(posicion, fila):
        # La primera copia disponible es la propuesta principal. Las demás
        # nacen como «se borra», pero la interfaz permite cambiar la
        # principal con un clic o conservar una adicional («también»).
        return ("quedarse" if posicion == 0 else "borrar",
                "casi duplicada: elige la copia que se queda", posicion == 0)

    for numero, filas in agrupar_filas(leer_csv(os.path.join(informe, "casi_duplicadas.csv"))):
        aceptar_grupo("casi", "Casi duplicadas", numero, filas, resolver_casi)

    prop_sueltas = {}
    for fila in leer_csv(os.path.join(informe, "sospechosas.csv")):
        if fila["relativa"] not in info_grupo:
            prop_sueltas[fila["relativa"]] = ("Sospechosas", "dudosa", fila["motivos"])

    thumbs = os.path.join(informe, "thumbs")
    os.makedirs(thumbs, exist_ok=True)
    datos = []
    for i, fila in enumerate(inventario):
        rel = fila["relativa"]
        if rel in info_grupo:
            info = info_grupo[rel]
            grupo = info["grupo"]
            estado = info["estado"]
            motivo = info["motivo"]
            grupo_id = info["grupo_id"]
            grupo_tipo = info["grupo_tipo"]
            grupo_num = info["grupo_num"]
            principal = info["principal"]
        else:
            grupo, estado, motivo = prop_sueltas.get(rel, ("Resto", "quedarse", ""))
            grupo_id = ""
            grupo_tipo = ""
            grupo_num = ""
            principal = False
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
        datos.append({
            "relativa": rel,
            "fecha": fila["fecha"][:10],
            "mb": float(fila["tam_mb"]),
            "grupo": grupo,
            "estado": estado,
            "motivo": motivo,
            "thumb": thumb,
            "grupo_id": grupo_id,
            "grupo_tipo": grupo_tipo,
            "grupo_num": grupo_num,
            "rol": "principal" if principal else "",
        })

    # Garantiza una sola principal por grupo aunque un CSV antiguo trajera
    # más de una propuesta de conservación: las demás quedan como «también».
    grupos_en_datos = {}
    for dato in datos:
        if dato["grupo_id"]:
            grupos_en_datos.setdefault(dato["grupo_id"], []).append(dato)
    for miembros in grupos_en_datos.values():
        principales = [d for d in miembros if d["rol"] == "principal"]
        if len(principales) > 1:
            for extra in principales[1:]:
                extra["rol"] = "tambien"
        elif not principales:
            for dato in miembros:
                if dato["estado"] == "quedarse":
                    dato["rol"] = "principal"
                    break
        for dato in miembros:
            if dato["estado"] == "quedarse" and dato["rol"] == "":
                dato["rol"] = "tambien"

    pagina = PLANTILLA.replace("__DATOS__", json.dumps(datos, ensure_ascii=False))
    salida = os.path.join(informe, "revision.html")
    with open(salida, "w", encoding="utf-8") as f:
        f.write(pagina)
    print("Interfaz creada:", salida)
    print("Ábrela con doble clic en el navegador. Todo es local, sin internet.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

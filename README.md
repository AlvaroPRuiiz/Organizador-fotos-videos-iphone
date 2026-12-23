# Organizador de fotos del iPhone para disco duro (Windows)

Herramienta reutilizable para limpiar y clasificar una galería grande de
iPhone **antes** de pasarla a un disco duro, sin hacerlo a mano y sin subir
las fotos a ningún sitio: todo el trabajo pesado ocurre en local, en tu PC.

## Idea en una frase

Copias la galería tal cual por USB → el kit la analiza en local → revisas en
una **interfaz visual** qué se queda (verde) y qué se borra (rojo) → el kit
aplica tus decisiones creando la estructura final de carpetas y mandando los
descartes a una carpeta de cuarentena. Nada se borra directamente, nunca.

## Requisitos

- Windows con Python 3.10 o superior (python.org, marcando "Add to PATH").
- Recomendado: `pip install pillow` — activa miniaturas, detección de fotos
  casi duplicadas y de fotos borrosas. Sin Pillow, el inventario y las
  duplicadas exactas funcionan igual.

## Flujo de uso

### 0. Copia de seguridad
Conecta el iPhone por USB y copia toda la galería a una carpeta de trabajo
(p. ej. `D:\Fotos_por_ordenar`). No borres nada del iPhone hasta el final.

Opcional pero recomendable antes de copiar: en el iPhone, Fotos → Álbumes →
Duplicados, y fusiona los que proponga iOS.

### 1. Analizar — `1-analizar.bat`
Solo lee. Genera en la carpeta de trabajo una carpeta `_informe` con:
- `inventario.csv` — cada archivo con fecha real, tamaño y huella digital.
- `duplicadas.csv` — duplicadas exactas, con propuesta conservar/cuarentena.
- `casi_duplicadas.csv` — ráfagas y fotos casi idénticas.
- `sospechosas.csv` — posibles borrosas y capturas.
- `resumen.txt` — totales y GB recuperables.
- `laminas/` — láminas de miniaturas de los grupos conflictivos.

### 2. Revisar — `2-revisar.bat`
Crea `_informe\revision.html` y lo abre en tu navegador, **sin internet**:
- **Verde** = nos la quedamos · **Rojo** = se borra (cuarentena) ·
  **Amarillo** = dudosa.
- En los grupos de **duplicadas exactas** y **casi duplicadas**, las copias
  aparecen lado a lado en una misma tarjeta de grupo. La copia principal se
  ve más grande, en verde y con la etiqueta **SE QUEDA · PRINCIPAL**; las
  copias descartadas aparecen a su lado con **SE BORRA**.
- Si sales mejor en otra copia o prefieres otra versión, pulsa esa copia:
  pasará a ser la principal que se queda y la anterior pasará
  automáticamente a borrarse. Solo hay una principal por grupo.
- En las **casi duplicadas**, el botón **Quedarse también** permite conservar
  una copia adicional además de la principal, por si dos versiones merecen
  quedarse. Las dos se exportarán como `conservar`.
- Si el análisis detecta grupos solapados, cada foto se muestra en un solo
  grupo visible: primero tienen prioridad las duplicadas exactas y después
  las casi duplicadas con al menos dos fotos aún no asignadas.
- Las fotos fuera de grupo conservan el comportamiento anterior: pulsa una
  foto para cambiar su decisión.
- Filtra por grupo (duplicadas, casi duplicadas, sospechosas, resto), busca
  por nombre y mira los contadores con fotos y GB de cada columna; se
  actualizan al momento con cada cambio.
- Al terminar, pulsa **Exportar órdenes**: descarga `ordenes.csv`, que debes
  guardar dentro de `_informe`. El formato no cambia
  (`relativa,accion,destino`): la copia elegida y cualquier «también» salen
  como `conservar`, y las demás copias del grupo como `cuarentena`.

### 3. Aplicar — `3-aplicar-simulacion.bat` y `4-aplicar-real.bat`
Primero en simulación: escribe en `_informe\registro_aplicar.txt` todo lo que
haría, sin tocar nada. Si el registro convence, la versión real mueve:
- `organizar` → `Fotos organizadas\<destino>` (p. ej. `2024\08 - Vacaciones`)
- `cuarentena` → `_Cuarentena\`
- `conservar` → se queda donde está

`aplicar.py` jamás sobrescribe un archivo: si el destino existe, añade
sufijo `_2`, `_3`…

### 4. Cierre
Revisa `_Cuarentena` unos días. Solo cuando la copia organizada del disco
esté verificada, vacía la cuarentena y libera el iPhone.

## Seguridad por diseño

- La fase 1 no escribe fuera de `_informe`.
- Ninguna fase borra: el descarte es siempre un movimiento a cuarentena.
- La interfaz de revisión es un HTML local: las fotos nunca salen del PC.
- Los informes CSV y las láminas pesan megas: son lo único que hace falta
  compartir para pedir ayuda con la clasificación.

## Estructura del proyecto

| Archivo | Qué hace |
|---|---|
| `analizar.py` | Inventario, hashes, duplicadas, casi duplicadas, borrosas, láminas |
| `revisar.py` | Genera la interfaz visual verde/rojo (`revision.html`) |
| `aplicar.py` | Aplica `ordenes.csv` (simulación por defecto; `--real` para mover) |
| `*.bat` | Lanzadores de doble clic para Windows |

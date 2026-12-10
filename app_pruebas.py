import base64
from pathlib import Path

import pandas as pd
import streamlit as st
import streamlit.components.v1 as components

st.set_page_config(page_title="Escenarios INALDE", layout="wide")

XLSX = str(Path(__file__).parent / "Modelo_Datos_Escenarios_INALDE_pruebas.xlsx")
AREA_SABANA = 1407577      # Área Campus Sabana (hoja G_Área)
AREA_INALDE = 26800        # Área INALDE (hoja G_Área)
PCT_INALDE = 1.9           # % mostrado en la tarjeta superior derecha del informe original
NAVY, RED, GREEN = "#14146e", "#e0405a", "#00b050"
MAX_ESC = 3                # máximo de escenarios que se comparan a la vez (3 paneles)
POR_DEFECTO = [1, 3, 6]


@st.cache_data
def load(version):          # "version" = fecha de modificación del Excel: si cambia el archivo, se recarga solo
    k = pd.read_excel(XLSX, sheet_name="Resumen_KPIs").set_index("Escenario")
    img = pd.read_excel(XLSX, sheet_name="Imagenes").set_index("Escenario")
    ev = pd.read_excel(XLSX, sheet_name="Evaluación")
    ev = ev[ev["KIP"] != "Total"].set_index("KIP")      # criterios calificados de 1 a 5
    ev.columns = [int(c) for c in ev.columns]
    return k, img, ev.sum(), len(ev) * 5                 # total por escenario y puntaje máximo


k, img, TOTAL_EVAL, MAX_PUNTOS = load(Path(XLSX).stat().st_mtime)

# Si existe la carpeta "imagenes/" (creada con optimizar_imagenes.py) se usan esas versiones livianas;
# si no, se usan los links del Excel (ibb.co), que pueden cargar lento por el peso de los PNG.
CARPETA_IMG = Path(__file__).parent / "imagenes"


@st.cache_data
def _leer_imagen(ruta, version):
    return "data:image/jpeg;base64," + base64.b64encode(Path(ruta).read_bytes()).decode()


def imagen_local(nombre):
    f = CARPETA_IMG / nombre
    if f.exists():
        return _leer_imagen(str(f), f.stat().st_mtime)
    return None


def fuente(e, slug, url):
    return imagen_local(f"esc{e}_{slug}.jpg") or url


fmt = lambda v: f"{v:,.0f}".replace(",", ".")
pct = lambda v: pct1(v / AREA_SABANA)     # % sobre el campus Sabana, con 1 decimal
pct1 = lambda v: f"{v * 100:.1f} %".replace(".", ",")

CSS = f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Open+Sans:wght@800&display=swap');
/* Todo el diseño escala con el ancho del marco: 87.5rem = 1400px */
html {{ font-size:min(16px, calc(100vw / 87.5)) !important; }}
.stApp {{ background:#e9e9e9; }}
header[data-testid="stHeader"] {{ display:none; }}
.block-container {{ padding:1rem 1rem 0 1rem; max-width:87.5rem; width:100%; }}
/* Fila superior: título | espacio libre | tarjetas */
.st-key-hdr div[data-testid="stColumn"]:nth-child(1), .st-key-hdr div[data-testid="stColumn"]:nth-child(3) {{ flex:0 0 auto !important; }}
.st-key-hdr div[data-testid="stColumn"]:nth-child(2) {{ flex:1 1 0 !important; }}
/* Alinear al centro vertical título, filtro y tarjetas (sin huecos extra arriba/abajo) */
.st-key-hdr div[data-testid="stHorizontalBlock"] {{ align-items:center !important; }}
.st-key-hdr div[data-testid="stColumn"] {{ align-self:center !important; justify-content:center !important; }}
.st-key-hdr div[data-testid="stVerticalBlock"] {{ gap:0 !important; justify-content:center !important; }}
.st-key-hdr div[data-testid="stWidgetLabel"] {{ display:none !important; }}
.st-key-hdr div[data-testid="stElementContainer"], .st-key-hdr div[data-testid="stMarkdown"], .st-key-hdr div[data-testid="stMarkdownContainer"] {{ margin:0 !important; padding:0 !important; }}
.st-key-hdr div[data-testid="stElementContainer"]:has(> style), .st-key-hdr div[data-testid="stElementContainer"]:empty {{ display:none !important; }}
.resumen {{ display:grid; grid-template-columns:11rem repeat(3, 1fr); margin:2rem 0 0.9rem 0; font-family:Segoe UI,Arial,sans-serif; }}
.gh {{ color:#fff; font-weight:400; font-size:0.8rem; text-align:center; line-height:1.1; padding:0.5rem 0.5rem; margin:0 0.3rem;
      border-radius:0.75rem 0.75rem 0 0; display:flex; align-items:center; justify-content:center; box-shadow:0 -0.1rem 0.3rem rgba(0,0,0,.12); }}
.gl {{ background:#2f4b5e; color:#fff; font-weight:700; font-size:0.78rem; padding:0.4rem 0.8rem; margin:0.3rem 0.6rem 0.3rem 0;
      border-radius:0.4rem; display:flex; align-items:center; justify-content:flex-end; text-align:right; }}
.gc {{ background:#fff; margin:0 0.3rem; padding:0.3rem 0.5rem; display:flex; align-items:center; justify-content:center;
      border-bottom:0.125rem solid; box-shadow:-0.15rem 0 0.3rem -0.15rem rgba(0,0,0,.2), 0.15rem 0 0.3rem -0.15rem rgba(0,0,0,.2); }}
.bd {{ display:inline-flex; align-items:center; gap:0.35rem; padding:0.1rem 0.7rem; border-radius:0.9rem; font-weight:700; font-size:0.85rem; }}
.gc.ult {{ border-bottom:none; }}
.gf {{ background:#fff; margin:0 0.3rem; height:0.4rem; border-radius:0 0 0.75rem 0.75rem; box-shadow:0 0.15rem 0.3rem rgba(0,0,0,.15); }}
.thumb {{ width:100%; height:100%; background-size:cover; background-position:center; filter:grayscale(100%); border:0.125rem solid #fff; box-sizing:border-box; box-shadow:0 0.125rem 0.25rem rgba(0,0,0,.2); }}
.pill-group {{ display:flex; gap:1.125rem; justify-content:flex-end; }}
.pill-group .pill {{ margin-right:0; }}
.dash-title {{ font-family:'Open Sans','Segoe UI',Arial,sans-serif; font-size:2rem; font-weight:400; color:#000; line-height:1.1; white-space:nowrap; }}
.pill {{ display:inline-block; vertical-align:top; text-align:left; background:#f4f4f4; border-radius:0.875rem; padding:0.375rem 1.375rem;
        margin-right:1.125rem; box-shadow:0 0.125rem 0.25rem rgba(0,0,0,.2); color:#6e1a2a; font-family:Segoe UI,Arial; }}
.pill .t {{ display:block; font-size:0.75rem; font-weight:700; color:#555; margin:0 0 0.125rem 0; }}
.pill b {{ font-size:1.625rem; }} .pill span {{ font-size:0.875rem; font-weight:700; margin:0 1.5rem 0 0.25rem; }}
.pill i {{ font-style:normal; font-size:1.5rem; color:#b0303f; }}
/* Tarjeta 1: números en azul marino (la tarjeta 2 conserva el vinotinto) */
.pill.pill-azul {{ color:#10285c; }}
.pill.pill-azul i {{ color:#3b5b9a; }}
.panel {{ position:relative; width:100%; aspect-ratio:1 / 1; background-size:cover; background-position:center;
         font-family:Segoe UI,Arial,sans-serif; overflow:hidden; }}
.ptitle {{ text-align:center; padding:0.7rem 0.625rem; margin-bottom:0.1rem; background:transparent; border-radius:0.5rem;
          box-shadow:none; font-family:Segoe UI,Arial,sans-serif;
          color:{NAVY}; font-weight:400; font-size:1.1875rem; }}
.info {{ position:absolute; left:0; bottom:0; top:36%; width:62%; background:rgba(255,255,255,.72);
        padding:0.625rem 0.75rem 0.75rem; box-sizing:border-box; display:flex; flex-direction:column; }}
.row {{ margin-bottom:0.3125rem; }}
.lbl {{ font-size:0.875rem; color:#222; line-height:1.05; margin:0; }}
.val {{ font-size:1.3rem; font-weight:700; line-height:1.1; }} .val small {{ font-size:0.8125rem; font-weight:700; color:#111; margin:0 0.875rem 0 0.375rem; }}
.pc {{ font-size:1.375rem; font-weight:600; }}
.ed {{ display:flex; gap:1.3rem; margin-top:0.5rem; }}
.ed .val {{ color:#000; font-size:1.3125rem; }}
div[data-testid="stElementContainer"]:has(div[data-testid="stButtonGroup"]),
div[data-testid="stElementContainer"]:has(div[data-testid="stPills"]) {{ display:flex !important; justify-content:center !important; width:100% !important; }}
div[data-testid="stPills"], div[data-testid="stButtonGroup"] {{ display:flex !important; justify-content:center !important; width:auto !important; margin:0 auto !important; }}
div[data-testid="stPills"] *, div[data-testid="stButtonGroup"] * {{ justify-content:center !important; }}
div[data-testid="stPills"] button {{ border-radius:0; }}
/* Selectores de escenario (uno por panel): sin seleccionar = blanco; seleccionado = relleno pizarra, sin borde rojo */
div[data-testid="stButtonGroup"] button {{ background:#ffffff !important; border:1px solid #cfcfcf !important; box-shadow:none !important; outline:none !important; }}
div[data-testid="stButtonGroup"] button, div[data-testid="stButtonGroup"] button * {{ color:#2f4b5e !important; }}
div[data-testid="stButtonGroup"] button:hover {{ background:#eef1f3 !important; }}
div[data-testid="stButtonGroup"] button[data-testid="stBaseButton-pillsActive"],
div[data-testid="stButtonGroup"] button[kind="pillsActive"],
div[data-testid="stButtonGroup"] button[aria-checked="true"],
div[data-testid="stButtonGroup"] button[aria-pressed="true"] {{ background:#2f4b5e !important; border:1px solid #2f4b5e !important; }}
div[data-testid="stButtonGroup"] button[data-testid="stBaseButton-pillsActive"] *,
div[data-testid="stButtonGroup"] button[kind="pillsActive"] *,
div[data-testid="stButtonGroup"] button[aria-checked="true"] *,
div[data-testid="stButtonGroup"] button[aria-pressed="true"] *,
div[data-testid="stButtonGroup"] button[data-testid="stBaseButton-pillsActive"],
div[data-testid="stButtonGroup"] button[kind="pillsActive"],
div[data-testid="stButtonGroup"] button[aria-checked="true"],
div[data-testid="stButtonGroup"] button[aria-pressed="true"] {{ color:#ffffff !important; }}
/* Ampliar imagen al hacer clic: la imagen se agranda JUSTO ENCIMA del área de las 3 imágenes y el resto de la pantalla se oscurece (clic sobre la imagen ampliada para cerrar) */
details.zoom > summary {{ list-style:none; cursor:zoom-in; display:block; width:100%; height:100%; outline:none; }}
details.zoom > summary::-webkit-details-marker {{ display:none; }}
details.zp {{ width:100%; aspect-ratio:1 / 1; }}
/* Miniatura del plano: alto fijo y compacto (para que el dashboard no crezca hacia abajo). Cambia 9.5rem para hacerla más alta o más baja. */
details.zt {{ width:100%; height:9.5rem; margin-top:0.5rem; }}
/* la fila de paneles es la referencia de posición del zoom */
div[data-testid="stHorizontalBlock"]:has(details.zoom) {{ position:relative; }}
div[data-testid="stHorizontalBlock"]:has(details.zoom) :is(div[data-testid="stColumn"], div[data-testid="stVerticalBlock"], div[data-testid="stElementContainer"], div[data-testid="stMarkdown"], div[data-testid="stMarkdownContainer"]) {{ position:static !important; }}
details.zoom[open] > summary {{ position:absolute; inset:0; width:auto; height:auto; z-index:1000; background:rgba(0,0,0,.88);
    box-shadow:0 0 0 200vmax rgba(0,0,0,.82); display:flex; align-items:center; justify-content:center; cursor:zoom-out; }}
details.zoom[open] .panel, details.zoom[open] .thumb {{ width:100%; height:100%; aspect-ratio:auto; background-size:contain; background-repeat:no-repeat;
    background-position:center; background-color:transparent; filter:none; border:none; box-shadow:none; margin:0; overflow:visible; }}
details.zoom[open] .info {{ display:none; }}
/* Mantener siempre la vista de escritorio (3 paneles lado a lado), también dentro de Canva */
div[data-testid="stHorizontalBlock"] {{ flex-wrap:nowrap !important; }}
div[data-testid="stColumn"] {{ min-width:0 !important; flex:1 1 0 !important; width:auto !important; }}
</style>
"""

TARJETAS = (
    '<div class="pill-group">'
    f'<span class="pill pill-azul"><span class="t">Área total predios U. Sabana</span><b>{fmt(AREA_SABANA)}</b><span>m2</span><i>100 %</i></span>'
    f'<span class="pill"><span class="t">Área de Campus INALDE Hoy</span><b>{fmt(AREA_INALDE)}</b><span>m2</span><i>{PCT_INALDE} %</i></span>'
    '</div>'
)

# ---------- Tres filtros independientes: uno encima de cada panel ----------
# Cada panel tiene su propio selector (claves "esc_0", "esc_1", "esc_2").
# Se inicializan con los escenarios por defecto (1, 3 y 6).
for i, e in enumerate(POR_DEFECTO[:MAX_ESC]):
    if f"esc_{i}" not in st.session_state:
        st.session_state[f"esc_{i}"] = e
        st.session_state[f"esc_prev_{i}"] = e


def _al_cambiar(i):
    """Cada panel siempre muestra un escenario: si se desmarca el actual, se restaura.
    Para cambiar basta con hacer clic en otro escenario.
    Un escenario ya elegido en otro panel no se puede elegir (también se restaura)."""
    nuevo = st.session_state[f"esc_{i}"]
    otros = [st.session_state[f"esc_{j}"] for j in range(MAX_ESC) if j != i]
    if nuevo is None or nuevo in otros:
        st.session_state[f"esc_{i}"] = st.session_state[f"esc_prev_{i}"]
    else:
        st.session_state[f"esc_prev_{i}"] = nuevo


# ---------- Fila superior: título | (espacio libre) | tarjetas ----------
with st.container(key="hdr"):
    c_tit, c_fil, c_tar = st.columns(3, vertical_alignment="center")
    with c_tit:
        st.markdown(CSS + '<div class="dash-title">Análisis de Escenarios</div>', unsafe_allow_html=True)
    with c_tar:
        st.markdown(TARJETAS, unsafe_allow_html=True)

# escenario elegido en cada panel, en el orden de los paneles (izquierda → derecha)
sel = [st.session_state[f"esc_{i}"] for i in range(MAX_ESC)]

# ---------- Tabla resumen (cambia con los 3 filtros de los paneles) ----------
VERDE = ("#c6efce", "#006100", "✔")
AMARILLO = ("#ffeb9c", "#7a5200", "●")
ROJO = ("#ffc7ce", "#9c0006", "✖")
COL_COLORES = ["#579EE0", "#4C8ECB", "#2E71B3"]   # colores de las cabeceras por columna
VACIO = '<div class="g0"></div>'


def semaforo(valor, valores, mayor_es_mejor):
    """Verde = mejor, rojo = peor, amarillo = el del medio (o todos iguales)."""
    mx, mn = max(valores), min(valores)
    if mx == mn:
        return AMARILLO
    mejor, peor = (VERDE, ROJO) if mayor_es_mejor else (ROJO, VERDE)
    if valor == mx:
        return mejor
    if valor == mn:
        return peor
    return AMARILLO


def fila_tabla(nombre, valor_fn, texto_fn, mayor_es_mejor, ultima=False):
    vals = [valor_fn(e) for e in sel]
    html = f'<div class="gl">{nombre}</div>'
    for i in range(MAX_ESC):
        if i >= len(sel):
            html += VACIO
            continue
        bg, fg, ico = semaforo(vals[i], vals, mayor_es_mejor)
        html += (f'<div class="gc{" ult" if ultima else ""}" style="border-bottom-color:{COL_COLORES[i]}">'
                 f'<span class="bd" style="background:{bg};color:{fg}">{ico} {texto_fn(vals[i])}</span></div>')
    return html


cabecera = VACIO + "".join(
    f'<div class="gh" style="background:{COL_COLORES[i]}">{sel[i]}. {k.loc[sel[i], "Nombre"]}</div>'
    if i < len(sel) else VACIO for i in range(MAX_ESC))
pie = VACIO + "".join(
    f'<div class="gf"></div>' if i < len(sel) else VACIO for i in range(MAX_ESC))
resumen = (
    '<div class="resumen">' + cabecera
    # área urbanizable: más alto = verde, más bajo = rojo
    + fila_tabla("Área urbanizable (m²)", lambda e: k.loc[e, "Area Urbanizable"], fmt, True)
    # % del campus: al contrario, más alto = rojo, más bajo = verde
    + fila_tabla("% del campus Sabana", lambda e: k.loc[e, "Area Urbanizable"] / AREA_SABANA, pct1, False)
    # matriz de evaluación (calificación 1-5 por criterio): más puntos = verde, menos = rojo
    + fila_tabla(f"E. Cualitativa (máx {MAX_PUNTOS})", lambda e: TOTAL_EVAL[e], lambda v: f"{v:.0f}", True, ultima=True)
    + pie + '</div>'
)
st.markdown(resumen, unsafe_allow_html=True)

# ---------- Paneles (uno por escenario seleccionado) ----------
cols = st.columns(3, gap="medium")


def dato(lbl, valor, color, porc=None):
    p = f'<span class="pc" style="color:{color}">{porc}</span>' if porc else ""
    return (f'<div class="row"><div class="lbl">{lbl}</div>'
            f'<span class="val" style="color:{color}">{fmt(valor)}<small>m2</small></span>{p}</div>')


for i, col in enumerate(cols):
    if i >= len(sel):
        continue
    with col:
        # filtro independiente de este panel: los escenarios ya elegidos en los otros
        # paneles se ven transparentes y no se pueden seleccionar
        opciones = list(k.index)
        ocupados = [opciones.index(sel[j]) + 1 for j in range(MAX_ESC) if j != i and sel[j] in opciones]
        if ocupados:
            reglas = ", ".join(f'.st-key-filtro_{i} div[data-testid="stButtonGroup"] button:nth-of-type({n})'
                               for n in ocupados)
            st.markdown(f"<style>{reglas} {{ opacity:.3 !important; pointer-events:none !important; cursor:not-allowed !important; }}</style>",
                        unsafe_allow_html=True)
        with st.container(key=f"filtro_{i}"):
            st.pills(f"Escenario panel {i + 1}", opciones, selection_mode="single", key=f"esc_{i}",
                     on_change=_al_cambiar, args=(i,), label_visibility="collapsed")
        e = st.session_state[f"esc_{i}"]
        r = k.loc[e]
        if pd.isna(img.loc[e, "Opción 2"]):      # el escenario 7 no tiene Opción 2
            fondo = fuente(e, "propuesta", img.loc[e, "Imagen Propuesta"])
        else:
            fondo = fuente(e, "opcion2", img.loc[e, "Opción 2"])
        plano = fuente(e, "plano", img.loc[e, "Imagen Plano"])
        html = (
            f'<div class="ptitle">{r["Nombre"]}</div>'
            f'<details class="zoom zp"><summary><div class="panel" style="background-image:url(\'{fondo}\')">'
            f'<div class="info">'
            + dato("Área adicional", r["Área Adicional"], NAVY)
            + dato("Área total", r["Area Total Nueva"], NAVY, pct(r["Area Total Nueva"]))
            + dato("Área afectada", r["Área Afectada"], RED)
            + dato("Área urbanizable", r["Area Urbanizable"], GREEN, pct(r["Area Urbanizable"]))
            + f'<div class="ed"><div><div class="lbl">Edificabilidad</div>'
              f'<span class="val">{fmt(r["Edificabilidad"])}<small>m2</small></span></div>'
              f'<div><div class="lbl">Huella</div>'
              f'<span class="val">{fmt(r["Huella"])}<small>m2</small></span></div></div>'
            f'</div></div></summary></details>'
        )
        # miniatura del plano en blanco y negro, debajo del panel
        html += (f'<details class="zoom zt"><summary>'
                 f'<div class="thumb" style="background-image:url(\'{plano}\')"></div></summary></details>')
        st.markdown(html, unsafe_allow_html=True)

# ---------- Llenar el alto de la ventana (p. ej. al incrustar en Canva) ----------
# Si el dashboard es más bajo que la ventana, las miniaturas del plano crecen hasta
# ocupar el espacio que sobra abajo. Si el contenido ya es más alto, no cambia nada.
st.markdown('<style>.st-key-ajuste_alto { display:none !important; }</style>', unsafe_allow_html=True)
with st.container(key="ajuste_alto"):
    components.html("""
<script>
(function () {
  const w = window.parent, d = w.document;
  const BASE = 9.5 * parseFloat(getComputedStyle(d.documentElement).fontSize);  // alto normal de la miniatura
  const MARGEN = 16;   // px libres al final
  function ajustar() {
    const mins = d.querySelectorAll('details.zt');
    if (!mins.length) return;
    const sc = d.querySelector('[data-testid="stMain"]') || d.scrollingElement;
    const scroll = (sc ? sc.scrollTop : 0) + (w.scrollY || 0);
    let fondo = 0, actual = 0;
    mins.forEach(m => { const r = m.getBoundingClientRect(); fondo = Math.max(fondo, r.bottom + scroll); actual = r.height; });
    const nuevo = Math.max(BASE, Math.floor(actual + (w.innerHeight - MARGEN - fondo)));
    if (Math.abs(nuevo - actual) > 1) mins.forEach(m => { m.style.height = nuevo + 'px'; });
  }
  let t = null;
  const programar = () => { clearTimeout(t); t = setTimeout(ajustar, 120); };
  w.addEventListener('resize', programar);
  new w.MutationObserver(programar).observe(d.body, { childList: true, subtree: true });
  [0, 300, 1000, 2500].forEach(ms => setTimeout(ajustar, ms));
})();
</script>
""", height=0)

import pandas as pd
import streamlit as st

st.set_page_config(page_title="Escenarios INALDE", layout="wide")

XLSX = "Modelo_Datos_Escenarios_INALDE_pruebas.xlsx"
AREA_SABANA = 1407577      # Área Campus Sabana (hoja G_Área)
AREA_INALDE = 26800        # Área INALDE (hoja G_Área)
PCT_INALDE = 1.9            # % mostrado en la tarjeta superior derecha del informe original
NAVY, RED, GREEN = "#14146e", "#e0405a", "#00b050"


@st.cache_data
def load():
    k = pd.read_excel(XLSX, sheet_name="Resumen_KPIs").set_index("Escenario")
    img = pd.read_excel(XLSX, sheet_name="Imagenes").set_index("Escenario")
    return k, img


k, img = load()
fmt = lambda v: f"{v:,.0f}".replace(",", ".")
pct = lambda v: f"{v / AREA_SABANA * 100:.0f} %"


# ---------- Tabla resumen (cambia con los escenarios elegidos en los 3 paneles) ----------
defaults = [1, 3, 6]
sel = [st.session_state.get(f"p{d}") or d for d in defaults]


pct1 = lambda v: f"{v * 100:.1f} %".replace(".", ",")


VERDE = ("#c6efce", "#006100", "✔")
AMARILLO = ("#ffeb9c", "#7a5200", "●")
ROJO = ("#ffc7ce", "#9c0006", "✖")
COL_COLORES = ["#00b4c5", "#2f4b5e", "#ff5a1f"]   # turquesa, pizarra, naranja (cabeceras)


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


def fila(nombre, valor_fn, texto_fn, mayor_es_mejor, ultima=False):
    vals = [valor_fn(e) for e in sel]
    html = f'<div class="gl">{nombre}</div>'
    for v, c in zip(vals, COL_COLORES):
        bg, fg, ico = semaforo(v, vals, mayor_es_mejor)
        html += (f'<div class="gc{" ult" if ultima else ""}" style="border-bottom-color:{c}">'
                 f'<span class="bd" style="background:{bg};color:{fg}">{ico} {texto_fn(v)}</span></div>')
    return html


cabecera = '<div class="g0"></div>' + "".join(
    f'<div class="gh" style="background:{c}">{e}. {k.loc[e, "Nombre"]}</div>'
    for e, c in zip(sel, COL_COLORES))
pie = '<div class="g0"></div>' + "".join(f'<div class="gf" style="--c:{c}"></div>' for c in COL_COLORES)
resumen = (
    '<div class="resumen">' + cabecera
    # área urbanizable: más alto = verde, más bajo = rojo
    + fila("Área urbanizable (m²)", lambda e: k.loc[e, "Area Urbanizable"], fmt, True)
    # % del campus: al contrario, más alto = rojo, más bajo = verde
    + fila("% del campus Sabana", lambda e: k.loc[e, "Area Urbanizable"] / AREA_SABANA, pct1, False, ultima=True)
    + pie + '</div>'
)

st.markdown(f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Open+Sans:wght@800&display=swap');
/* Todo el diseño escala con el ancho del marco: 87.5rem = 1400px */
html {{ font-size:min(16px, calc(100vw / 87.5)) !important; }}
.stApp {{ background:#e9e9e9; }}
header[data-testid="stHeader"] {{ display:none; }}
.block-container {{ padding:1rem 1rem 0 1rem; max-width:87.5rem; width:100%; }}
.pills-top {{ margin-bottom:0.75rem; display:flex; align-items:center; gap:1.5rem; }}
.resumen {{ display:grid; grid-template-columns:11rem repeat(3, 1fr); margin:0 0 0.9rem 0; font-family:Segoe UI,Arial,sans-serif; }}
.gh {{ color:#fff; font-weight:400; font-size:0.8rem; text-align:center; line-height:1.1; padding:0.5rem 0.5rem; margin:0 0.3rem;
      border-radius:0.75rem 0.75rem 0 0; display:flex; align-items:center; justify-content:center; box-shadow:0 -0.1rem 0.3rem rgba(0,0,0,.12); }}
.gl {{ background:#2f4b5e; color:#fff; font-weight:700; font-size:0.78rem; padding:0.4rem 0.8rem; margin:0.3rem 0.6rem 0.3rem 0;
      border-radius:0.4rem; display:flex; align-items:center; justify-content:flex-end; text-align:right; }}
.gc {{ background:#fff; margin:0 0.3rem; padding:0.3rem 0.5rem; display:flex; align-items:center; justify-content:center;
      border-bottom:0.125rem solid; box-shadow:-0.15rem 0 0.3rem -0.15rem rgba(0,0,0,.2), 0.15rem 0 0.3rem -0.15rem rgba(0,0,0,.2); }}
.bd {{ display:inline-flex; align-items:center; gap:0.35rem; padding:0.1rem 0.7rem; border-radius:0.9rem; font-weight:700; font-size:0.85rem; }}
.gc.ult {{ border-bottom:none; }}
.gf {{ background:#fff; margin:0 0.3rem; height:0.4rem; border-radius:0 0 0.75rem 0.75rem; box-shadow:0 0.15rem 0.3rem rgba(0,0,0,.15); }}
.thumb {{ width:100%; height:9rem; margin-top:0.5rem; background-size:cover; background-position:center; filter:grayscale(100%); border:0.125rem solid #fff; box-sizing:border-box; box-shadow:0 0.125rem 0.25rem rgba(0,0,0,.2); }}
.pill-group {{ display:flex; gap:1.125rem; margin-left:auto; }}
.pill-group .pill {{ margin-right:0; }}
.dash-title {{ font-family:'Open Sans','Segoe UI',Arial,sans-serif; font-size:2rem; font-weight:400; color:#000; line-height:1.1; margin-right:3rem; white-space:nowrap; }}
.pill {{ display:inline-block; vertical-align:top; text-align:left; background:transparent; border-radius:0.875rem; padding:0.375rem 1.375rem;
        margin-right:1.125rem; box-shadow:0 0.125rem 0.25rem rgba(0,0,0,.2); color:#6e1a2a; font-family:Segoe UI,Arial; }}
.pill .t {{ display:block; font-size:0.75rem; font-weight:700; color:#555; margin:0 0 0.125rem 0; }}
.pill b {{ font-size:1.625rem; }} .pill span {{ font-size:0.875rem; font-weight:700; margin:0 1.5rem 0 0.25rem; }}
.pill i {{ font-style:normal; font-size:1.5rem; color:#b0303f; }}
.panel {{ position:relative; width:100%; aspect-ratio:1 / 1; background-size:cover; background-position:center;
         font-family:Segoe UI,Arial,sans-serif; overflow:hidden; }}
.ptitle {{ text-align:center; padding:0.7rem 0.625rem; margin-bottom:0.6rem; background:transparent; border-radius:0.5rem;
          box-shadow:0 0.125rem 0.25rem rgba(0,0,0,.15); font-family:Segoe UI,Arial,sans-serif;
          color:{NAVY}; font-weight:400; font-size:1.1875rem; }}
.info {{ position:absolute; left:0; bottom:0; top:36%; width:62%; background:rgba(255,255,255,.72);
        padding:0.625rem 0.75rem 0.75rem; box-sizing:border-box; display:flex; flex-direction:column; }}
.row {{ margin-bottom:0.3125rem; }}
.lbl {{ font-size:0.875rem; color:#222; line-height:1.05; margin:0; }}
.val {{ font-size:1.625rem; font-weight:700; line-height:1.1; }} .val small {{ font-size:0.8125rem; font-weight:700; color:#111; margin:0 0.875rem 0 0.375rem; }}
.pc {{ font-size:1.375rem; font-weight:600; }}
.ed {{ display:flex; gap:1.625rem; margin-top:0.5rem; }}
.ed .val {{ color:#000; font-size:1.3125rem; }}
div[data-testid="stElementContainer"]:has(div[data-testid="stButtonGroup"]),
div[data-testid="stElementContainer"]:has(div[data-testid="stPills"]) {{ display:flex !important; justify-content:center !important; width:100% !important; }}
div[data-testid="stPills"], div[data-testid="stButtonGroup"] {{ display:flex !important; justify-content:center !important; width:auto !important; margin:0 auto !important; }}
div[data-testid="stPills"] *, div[data-testid="stButtonGroup"] * {{ justify-content:center !important; }}
div[data-testid="stPills"] button {{ border-radius:0; }}
/* Selector de escenarios: sin seleccionar = blanco; seleccionado = relleno pizarra, sin borde rojo */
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
/* Mantener siempre la vista de escritorio (3 paneles lado a lado), también dentro de Canva */
div[data-testid="stHorizontalBlock"] {{ flex-wrap:nowrap !important; }}
div[data-testid="stColumn"] {{ min-width:0 !important; flex:1 1 0 !important; width:auto !important; }}
</style>
<div class="pills-top">
 <div class="dash-title">Análisis de Escenarios</div>
 <div class="pill-group"><span class="pill"><span class="t">Área total predios U. Sabana</span><b>{fmt(AREA_SABANA)}</b><span>m2</span><i>100 %</i></span>
 <span class="pill"><span class="t">Área de Campus INALDE Hoy</span><b>{fmt(AREA_INALDE)}</b><span>m2</span><i>{PCT_INALDE} %</i></span></div>
</div>
{resumen}
""", unsafe_allow_html=True)

cols = st.columns(3, gap="medium")

for col, d in zip(cols, defaults):
    with col:
        e = st.pills("Escenario", list(k.index), default=d, key=f"p{d}",
                     label_visibility="collapsed") or d
        r = k.loc[e]
        fondo = img.loc[e, "Opción 2"]
        if pd.isna(fondo):                       # el escenario 7 no tiene Opción 2
            fondo = img.loc[e, "Imagen Propuesta"]

        def fila(lbl, valor, color, porc=None):
            p = f'<span class="pc" style="color:{color}">{porc}</span>' if porc else ""
            return (f'<div class="row"><div class="lbl">{lbl}</div>'
                    f'<span class="val" style="color:{color}">{fmt(valor)}<small>m2</small></span>{p}</div>')

        plano = img.loc[e, "Imagen Plano"]
        html = (
            f'<div class="ptitle">{r["Nombre"]}</div>'
            f'<div class="panel" style="background-image:url(\'{fondo}\')">'
            f'<div class="info">'
            + fila("Área adicional", r["Área Adicional"], NAVY)
            + fila("Área total", r["Area Total Nueva"], NAVY, pct(r["Area Total Nueva"]))
            + fila("Área afectada", r["Área Afectada"], RED)
            + fila("Área urbanizable", r["Area Urbanizable"], GREEN, pct(r["Area Urbanizable"]))
            + f'<div class="ed"><div><div class="lbl">Edificabilidad</div>'
              f'<span class="val">{fmt(r["Edificabilidad"])}<small>m2</small></span></div>'
              f'<div><div class="lbl">Huella</div>'
              f'<span class="val">{fmt(r["Huella"])}<small>m2</small></span></div></div>'
            f'</div></div>'
        )
        # miniatura del plano en blanco y negro, debajo del panel
        html += f'<div class="thumb" style="background-image:url(\'{plano}\')"></div>'
        st.markdown(html, unsafe_allow_html=True)

import pandas as pd
import streamlit as st

st.set_page_config(page_title="Escenarios INALDE", layout="wide")

XLSX = "Modelo_Datos_Escenarios_INALDE_pruebas.xlsx"
AREA_SABANA = 1407577      # Área Campus Sabana (hoja G_Área)
AREA_INALDE = 26800        # Área INALDE (hoja G_Área)
PCT_INALDE = 53            # % mostrado en la tarjeta superior derecha del informe original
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
urb_total = sum(k.loc[e, "Area Urbanizable"] for e in sel)


def celdas(fn):
    return "".join(f"<td>{fn(e)}</td>" for e in sel)


head = "".join(f'<th>{e}. {k.loc[e, "Nombre"]}</th>' for e in sel)
pct1 = lambda v: f"{v * 100:.1f} %".replace(".", ",")
max_urb = max(k.loc[e, "Area Urbanizable"] for e in sel)
resumen = (
    '<div class="resumen"><div class="rtitle">Resumen · área urbanizable ponderada</div><table>'
    f'<tr><th></th>{head}</tr>'
    f'<tr><td class="l">Área total (m²)</td>{celdas(lambda e: fmt(k.loc[e, "Area Total Nueva"]))}</tr>'
    f'<tr><td class="l">Área afectada (m²)</td>{celdas(lambda e: fmt(k.loc[e, "Área Afectada"]))}</tr>'
    f'<tr class="g"><td class="l">Área urbanizable (m²)</td>{celdas(lambda e: fmt(k.loc[e, "Area Urbanizable"]))}</tr>'
    f'<tr><td class="l">% urbanizable del predio</td>{celdas(lambda e: pct1(k.loc[e, "Area Urbanizable"] / k.loc[e, "Area Total Nueva"]))}</tr>'
    f'<tr><td class="l">% urbanizable del campus</td>{celdas(lambda e: pct1(k.loc[e, "Area Urbanizable"] / AREA_SABANA))}</tr>'
    f'<tr class="g"><td class="l">Ponderación entre escenarios</td>{celdas(lambda e: pct1(k.loc[e, "Area Urbanizable"] / urb_total))}</tr>'
    '</table></div>'
)

st.markdown(f"""
<style>
/* Todo el diseño escala con el ancho del marco: 87.5rem = 1400px */
html {{ font-size:min(16px, calc(100vw / 87.5)) !important; }}
.stApp {{ background:#e9e9e9; }}
header[data-testid="stHeader"] {{ display:none; }}
.block-container {{ padding:1rem 1rem 0 1rem; max-width:87.5rem; width:100%; }}
.pills-top {{ margin-bottom:1.375rem; display:flex; align-items:center; gap:1.5rem; }}
.resumen {{ flex:1; min-width:0; background:#f4f4f4; border-radius:0.875rem; padding:0.5rem 0.9rem; box-shadow:0 0.125rem 0.25rem rgba(0,0,0,.2); font-family:Segoe UI,Arial,sans-serif; }}
.rtitle {{ font-size:0.75rem; font-weight:700; color:#555; margin-bottom:0.25rem; }}
.resumen table {{ width:100%; border-collapse:collapse; font-size:0.75rem; }}
.resumen th {{ color:{NAVY}; font-weight:800; text-align:right; padding:0.1rem 0.4rem; line-height:1.1; vertical-align:bottom; }}
.resumen td {{ text-align:right; padding:0.15rem 0.4rem; color:#222; border-top:1px solid #ddd; }}
.resumen td.l {{ text-align:left; color:#444; }}
.resumen tr.g td {{ color:{GREEN}; font-weight:700; }}
.dash-title {{ font-family:Segoe UI,Arial,sans-serif; font-size:2rem; font-weight:800; color:{NAVY}; line-height:1.1; margin-right:3rem; white-space:nowrap; }}
.pill {{ display:inline-block; vertical-align:top; text-align:left; background:#f4f4f4; border-radius:0.875rem; padding:0.375rem 1.375rem;
        margin-right:1.125rem; box-shadow:0 0.125rem 0.25rem rgba(0,0,0,.2); color:#6e1a2a; font-family:Segoe UI,Arial; }}
.pill .t {{ display:block; font-size:0.75rem; font-weight:700; color:#555; margin:0 0 0.125rem 0; }}
.pill b {{ font-size:1.625rem; }} .pill span {{ font-size:0.875rem; font-weight:700; margin:0 1.5rem 0 0.25rem; }}
.pill i {{ font-style:normal; font-size:1.5rem; color:#b0303f; }}
.panel {{ position:relative; height:47.5rem; background-size:cover; background-position:center;
         font-family:Segoe UI,Arial,sans-serif; overflow:hidden; }}
.ptitle {{ position:absolute; top:0; left:0; right:0; padding:1.375rem 0.625rem; text-align:center;
          background:rgba(255,255,255,.62); color:{NAVY}; font-weight:800; font-size:1.1875rem; }}
.info {{ position:absolute; left:0; bottom:0; top:41%; width:56%; background:rgba(255,255,255,.72);
        padding:0.625rem 0.75rem 0.75rem; box-sizing:border-box; display:flex; flex-direction:column; }}
.row {{ margin-bottom:0.3125rem; }}
.lbl {{ font-size:0.875rem; color:#222; line-height:1.05; margin:0; }}
.val {{ font-size:1.625rem; font-weight:700; line-height:1.1; }} .val small {{ font-size:0.8125rem; font-weight:700; color:#111; margin:0 0.875rem 0 0.375rem; }}
.pc {{ font-size:1.375rem; font-weight:600; }}
.ed {{ display:flex; gap:1.625rem; margin-top:0.5rem; }}
.ed .val {{ color:#000; font-size:1.3125rem; }}
.thumb {{ flex:1 1 auto; min-height:5.625rem; margin-top:0.625rem; background-size:cover; background-position:center; border:0.125rem solid #fff; }}
div[data-testid="stElementContainer"]:has(div[data-testid="stButtonGroup"]),
div[data-testid="stElementContainer"]:has(div[data-testid="stPills"]) {{ display:flex !important; justify-content:center !important; width:100% !important; }}
div[data-testid="stPills"], div[data-testid="stButtonGroup"] {{ display:flex !important; justify-content:center !important; width:auto !important; margin:0 auto !important; }}
div[data-testid="stPills"] *, div[data-testid="stButtonGroup"] * {{ justify-content:center !important; }}
div[data-testid="stPills"] button {{ border-radius:0; }}
/* Mantener siempre la vista de escritorio (3 paneles lado a lado), también dentro de Canva */
div[data-testid="stHorizontalBlock"] {{ flex-wrap:nowrap !important; }}
div[data-testid="stColumn"] {{ min-width:0 !important; flex:1 1 0 !important; width:auto !important; }}
</style>
<div class="pills-top">
 <div class="dash-title">Análisis de<br>Escenarios</div>
 <span class="pill"><span class="t">Área total predios U. Sabana</span><b>{fmt(AREA_SABANA)}</b><span>m2</span><i>100 %</i></span>
 <span class="pill"><span class="t">Área de Campus INALDE Hoy</span><b>{fmt(AREA_INALDE)}</b><span>m2</span><i>{PCT_INALDE} %</i></span>
{resumen}
</div>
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
        plano = img.loc[e, "Imagen Plano"]

        def fila(lbl, valor, color, porc=None):
            p = f'<span class="pc" style="color:{color}">{porc}</span>' if porc else ""
            return (f'<div class="row"><div class="lbl">{lbl}</div>'
                    f'<span class="val" style="color:{color}">{fmt(valor)}<small>m2</small></span>{p}</div>')

        html = (
            f'<div class="panel" style="background-image:url(\'{fondo}\')">'
            f'<div class="ptitle">{r["Nombre"]}</div>'
            f'<div class="info">'
            + fila("Área adicional", r["Área Adicional"], NAVY)
            + fila("Área total", r["Area Total Nueva"], NAVY, pct(r["Area Total Nueva"]))
            + fila("Área afectada", r["Área Afectada"], RED)
            + fila("Área urbanizable", r["Area Urbanizable"], GREEN, pct(r["Area Urbanizable"]))
            + f'<div class="ed"><div><div class="lbl">Edificabilidad</div>'
              f'<span class="val">{fmt(r["Edificabilidad"])}<small>m2</small></span></div>'
              f'<div><div class="lbl">Huella</div>'
              f'<span class="val">{fmt(r["Huella"])}<small>m2</small></span></div></div>'
            f'<div class="thumb" style="background-image:url(\'{plano}\')"></div>'
            f'</div></div>'
        )
        st.markdown(html, unsafe_allow_html=True)

import pandas as pd
import streamlit as st

st.set_page_config(page_title="Escenarios INALDE", layout="wide")

XLSX = "Modelo_Datos_Escenarios_INALDE.xlsx"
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

st.markdown(f"""
<style>
.stApp {{ background:#e9e9e9; }}
header[data-testid="stHeader"] {{ display:none; }}
.block-container {{ padding-top:1rem; max-width:1500px; }}
.pills-top {{ margin-bottom:22px; }}
.pill {{ display:inline-block; vertical-align:top; text-align:left; background:#f4f4f4; border-radius:14px; padding:6px 22px;
        margin-right:18px; box-shadow:0 2px 4px rgba(0,0,0,.2); color:#6e1a2a; font-family:Segoe UI,Arial; }}
.pill .t {{ display:block; font-size:12px; font-weight:700; color:#555; margin:0 0 2px 0; }}
.pill b {{ font-size:26px; }} .pill span {{ font-size:14px; font-weight:700; margin:0 24px 0 4px; }}
.pill i {{ font-style:normal; font-size:24px; color:#b0303f; }}
.panel {{ position:relative; height:760px; background-size:cover; background-position:center;
         font-family:Segoe UI,Arial,sans-serif; overflow:hidden; }}
.ptitle {{ position:absolute; top:6px; left:0; right:0; padding:22px 10px; text-align:center;
          background:rgba(255,255,255,.62); color:{NAVY}; font-weight:800; font-size:19px; }}
.info {{ position:absolute; left:0; bottom:0; top:41%; width:56%; background:rgba(255,255,255,.72);
        padding:10px 12px 12px; box-sizing:border-box; display:flex; flex-direction:column; }}
.row {{ margin-bottom:5px; }}
.lbl {{ font-size:14px; color:#222; line-height:1.05; margin:0; }}
.val {{ font-size:26px; font-weight:700; line-height:1.1; }} .val small {{ font-size:13px; font-weight:700; color:#111; margin:0 14px 0 6px; }}
.pc {{ font-size:22px; font-weight:600; }}
.ed {{ display:flex; gap:26px; margin-top:8px; }}
.ed .val {{ color:#000; font-size:21px; }}
.thumb {{ flex:1 1 auto; min-height:90px; margin-top:10px; background-size:cover; background-position:center; border:2px solid #fff; }}
div[data-testid="stPills"], div[data-testid="stButtonGroup"], div[data-testid="stPills"] > div {{
    display:flex; justify-content:center; width:100%; }}
div[data-testid="stPills"] button {{ border-radius:0; }}
/* Mantener siempre la vista de escritorio (3 paneles lado a lado), también dentro de Canva */
.block-container {{ min-width:1100px; }}
div[data-testid="stHorizontalBlock"] {{ flex-wrap:nowrap !important; }}
div[data-testid="stColumn"] {{ min-width:0 !important; flex:1 1 0 !important; width:auto !important; }}
</style>
<div class="pills-top">
 <span class="pill"><span class="t">Área total predios U. Sabana</span><b>{fmt(AREA_SABANA)}</b><span>m2</span><i>100 %</i></span>
 <span class="pill"><span class="t">Área de Campus INALDE Hoy</span><b>{fmt(AREA_INALDE)}</b><span>m2</span><i>{PCT_INALDE} %</i></span>
</div>
""", unsafe_allow_html=True)

defaults = [1, 3, 6]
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

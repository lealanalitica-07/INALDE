"""Dashboard económico INALDE: ingresos, beneficios, costos, Valor Público y sensibilidad.

Recalcula el Valor Público y la RBC de cada alternativa cuando CAPEX, OPEX, Ingresos
o Beneficios suben o bajan un porcentaje, con la lógica de las hojas
'Valor Publico', 'RBC' y 'Sensibilidad' del caso económico.
"""
from datetime import datetime
from pathlib import Path

import altair as alt
import pandas as pd
import streamlit as st

st.set_page_config(page_title="Dashboard económico INALDE", layout="wide")

XLSX = Path(__file__).parent / "Datos_Sensibilidad_INALDE.xlsx"
MIL_MILLONES = 1e9

# Paleta del tablero
NAVY = "#0b2a55"
INK = "#1d2b3a"
SLATE = "#56687a"
GRIS = "#b6bfc9"
AZUL = "#1f7bf2"
AZUL_CLARO = "#a9cdfa"
ROJO = "#e8222e"
VERDE = "#11b33a"
AMARILLO = "#f5b324"

VARIABLES = {
    "CAPEX": "capex",
    "OPEX": "opex",
    "Ingresos": "ingresos",
    "Beneficios": "beneficios",
}
CONCEPTOS = ["Ingresos", "Beneficios", "Costos"]
COLORES_CONCEPTO = [AZUL_CLARO, AZUL, GRIS]


@st.cache_data
def cargar(version):        # "version" = fecha de modificación del Excel: si cambia, se recarga
    return pd.read_excel(XLSX, sheet_name="Componentes").set_index("Alternativa")


def calcular(d, capex=0.0, opex=0.0, ingresos=0.0, beneficios=0.0):
    """Totales, Valor Público y RBC con variaciones en fracción (0.10 = +10 %).

    TOTAL BENEFICIOS = (Lote + Ingresos + Costos evitados) × Factor cualitativo
    TOTAL COSTOS     = CAPEX + OPEX + Costos ambientales y sociales
    VALOR PÚBLICO    = Beneficios − Costos − Riesgos
    RBC              = Beneficios / (Costos + Riesgos)
    """
    ing = d["Ingresos"] * (1 + ingresos)
    ben = (d["Beneficios_Lote"] + ing + d["Costos_Evitados"]) * d["Factor_Cualitativo"] * (1 + beneficios)
    capex_v = d["CAPEX"] * (1 + capex)
    opex_v = d["OPEX"] * (1 + opex)
    cos = capex_v + opex_v + d["Costos_Amb_Soc"]
    return pd.DataFrame({
        "Ingresos": ing, "Beneficios": ben, "CAPEX": capex_v, "OPEX": opex_v, "Costos": cos,
        "Riesgos": d["Riesgos"], "Valor Público": ben - cos - d["Riesgos"], "RBC": ben / (cos + d["Riesgos"]),
    })


def miles(v, dec=1):
    return f"{v:,.{dec}f}".replace(",", "X").replace(".", ",").replace("X", ".")


def plata(v):
    return f"$ {miles(v / MIL_MILLONES)} mil M"


def corto(alt_nombre):
    return alt_nombre.replace("Alternativa ", "Alt. ")


datos = cargar(XLSX.stat().st_mtime)
ALTERNATIVAS = list(datos.index)

# =====================================================================
# Estilos
# =====================================================================
st.markdown(f"""
<style>
.stApp {{ background:#f4f6f9; }}
header[data-testid="stHeader"] {{ display:none; }}
.block-container {{ padding-top:0 !important; max-width:1400px; }}
.topbar {{ background:{NAVY}; margin:-1rem -100vw 1.2rem; padding:.85rem 100vw; display:flex; align-items:center; gap:2rem; }}
.topbar .marca {{ color:#fff; font-weight:700; font-size:1.35rem; letter-spacing:.2px; }}
.topbar .marca span {{ font-weight:400; opacity:.75; }}
.topbar .nav {{ color:#c9d4e3; font-size:.95rem; }}
.topbar .nav b {{ color:#fff; font-weight:600; border-bottom:3px solid {AZUL}; padding-bottom:.85rem; }}
.titulo {{ text-align:center; }}
.titulo h2 {{ margin:0; padding:0; color:{INK}; font-size:1.6rem; font-weight:700; }}
.titulo p {{ margin:0; color:#6b7785; font-size:.82rem; }}
div[class*="st-key-card"] {{ background:#fff; border-radius:4px; box-shadow:0 1px 3px rgba(16,24,40,.12);
    padding:1rem 1.1rem 1.1rem; }}
.card-titulo {{ font-weight:700; color:{INK}; font-size:.95rem; letter-spacing:.3px; text-transform:uppercase; margin-bottom:.2rem; }}
.kpis {{ display:grid; grid-template-columns:1fr 1fr; border:1px solid #e3e7ec; }}
.kpi {{ padding:1.1rem 1.4rem; border:1px solid #e3e7ec; position:relative; min-height:6.2rem; }}
.kpi .lbl {{ font-size:.92rem; }}
.kpi .val {{ font-size:2.1rem; line-height:1.15; font-weight:400; }}
.kpi .sub {{ font-size:.78rem; color:#8a96a3; padding-right:2.2rem; }}
.kpi .dot {{ position:absolute; right:1.4rem; top:50%; transform:translateY(-50%); width:1.5rem; height:1.5rem; border-radius:50%; }}
</style>
""", unsafe_allow_html=True)

st.markdown(
    '<div class="topbar"><div class="marca">INALDE <span>· Caso económico</span></div>'
    '<div class="nav"><b>Dashboard</b></div></div>',
    unsafe_allow_html=True,
)

# =====================================================================
# Fila de controles
# =====================================================================
c_izq, c_centro, c_der = st.columns([1.3, 1.4, 1.3], vertical_alignment="center")
with c_izq:
    alt_sel = st.selectbox("Alternativa de las tarjetas", ALTERNATIVAS, index=ALTERNATIVAS.index("Alternativa 1.2"))
with c_centro:
    hora = datetime.fromtimestamp(XLSX.stat().st_mtime).strftime("%d/%m/%Y %H:%M")
    st.markdown(f'<div class="titulo"><h2>Dashboard</h2><p>Datos actualizados {hora}</p></div>',
                unsafe_allow_html=True)
with c_der:
    v1, v2 = st.columns([1, 1.6])
    nombre_var = v1.selectbox("Variable", list(VARIABLES))
    desde, hasta = v2.slider("Rango de variación", -50, 50, (-10, 10), step=1, format="%d %%")
var = VARIABLES[nombre_var]

base = calcular(datos)
bajo = calcular(datos, **{var: desde / 100})
alto = calcular(datos, **{var: hasta / 100})


def config(chart):
    return chart.configure_view(stroke=None).configure_axis(
        grid=True, gridColor="#eef1f4", domain=False, tickColor="#eef1f4",
        labelColor="#8a96a3", titleColor="#8a96a3", labelFontSize=11, titleFontSize=11,
    ).configure_legend(labelColor=SLATE, labelFontSize=11, symbolSize=90, orient="top", title=None)


def card_titulo(txt):
    st.markdown(f'<div class="card-titulo">{txt}</div>', unsafe_allow_html=True)


orden_alt = [corto(a) for a in ALTERNATIVAS]

# =====================================================================
# Fila 1: barras por alternativa + Valor Público con sensibilidad
# =====================================================================
f1a, f1b = st.columns(2, gap="medium")

with f1a, st.container(key="card_barras"):
    card_titulo("Ingresos, beneficios y costos por alternativa")
    largo = base[CONCEPTOS].reset_index().melt(id_vars="Alternativa", var_name="Concepto", value_name="valor")
    largo["y"] = largo["valor"] / MIL_MILLONES
    largo["Alt"] = largo["Alternativa"].map(corto)
    largo["texto"] = largo["valor"].map(plata)
    vp = base["Valor Público"].reset_index()
    vp["y"] = vp["Valor Público"] / MIL_MILLONES
    vp["Alt"] = vp["Alternativa"].map(corto)
    vp["texto"] = vp["Valor Público"].map(plata)
    vp["Serie"] = "Valor Público"
    eje_x = alt.X("Alt:N", sort=orden_alt, title=None, axis=alt.Axis(labelAngle=0, grid=False))
    escala = alt.Scale(domain=CONCEPTOS + ["Valor Público"], range=COLORES_CONCEPTO + [SLATE])

    barras = alt.Chart(largo).mark_bar(cornerRadiusTopLeft=2, cornerRadiusTopRight=2, size=13).encode(
        x=eje_x, xOffset=alt.XOffset("Concepto:N", sort=CONCEPTOS),
        y=alt.Y("y:Q", title="Miles de millones $"),
        color=alt.Color("Concepto:N", scale=escala),
        tooltip=[alt.Tooltip("Alternativa:N"), alt.Tooltip("Concepto:N"), alt.Tooltip("texto:N", title="Monto")],
    )
    linea = alt.Chart(vp).mark_line(color=SLATE, strokeWidth=1.6, interpolate="monotone").encode(x=eje_x, y="y:Q")
    puntos = alt.Chart(vp).mark_circle(size=70, opacity=1).encode(
        x=eje_x, y="y:Q", color=alt.Color("Serie:N", scale=escala),
        tooltip=[alt.Tooltip("Alternativa:N"), alt.Tooltip("texto:N", title="Valor Público")],
    )
    cero = alt.Chart(pd.DataFrame({"u": [0]})).mark_rule(color="#c9d1da").encode(y="u:Q")
    st.altair_chart(config((barras + cero + linea + puntos).properties(height=300)), width="stretch")

with f1b, st.container(key="card_sens"):
    card_titulo(f"Valor Público con {nombre_var} de {desde:+d} % a {hasta:+d} %")
    banda = pd.DataFrame({
        "Alt": orden_alt, "Alternativa": ALTERNATIVAS,
        "lo": [min(a, b) / MIL_MILLONES for a, b in zip(bajo["Valor Público"], alto["Valor Público"])],
        "hi": [max(a, b) / MIL_MILLONES for a, b in zip(bajo["Valor Público"], alto["Valor Público"])],
        "base": base["Valor Público"].values / MIL_MILLONES,
        "t_bajo": bajo["Valor Público"].map(plata).values, "t_base": base["Valor Público"].map(plata).values,
        "t_alto": alto["Valor Público"].map(plata).values,
        "Serie": "Caso base",
    })
    eje_x2 = alt.X("Alt:N", sort=orden_alt, title=None, axis=alt.Axis(labelAngle=0, grid=False))
    tip = [alt.Tooltip("Alternativa:N"), alt.Tooltip("t_bajo:N", title=f"{nombre_var} {desde:+d} %"),
           alt.Tooltip("t_base:N", title="Caso base"), alt.Tooltip("t_alto:N", title=f"{nombre_var} {hasta:+d} %")]
    area = alt.Chart(banda).mark_area(color=ROJO, opacity=.13, interpolate="monotone").encode(
        x=eje_x2, y=alt.Y("lo:Q", title="Miles de millones $"), y2="hi:Q")
    borde_hi = alt.Chart(banda).mark_line(color=ROJO, strokeWidth=1, strokeDash=[3, 3], interpolate="monotone").encode(
        x=eje_x2, y="hi:Q")
    borde_lo = alt.Chart(banda).mark_line(color=ROJO, strokeWidth=1, strokeDash=[3, 3], interpolate="monotone").encode(
        x=eje_x2, y="lo:Q")
    linea_b = alt.Chart(banda).mark_line(color=ROJO, strokeWidth=1.8, interpolate="monotone").encode(x=eje_x2, y="base:Q")
    puntos_b = alt.Chart(banda).mark_circle(size=70, opacity=1).encode(
        x=eje_x2, y="base:Q", color=alt.Color("Serie:N", scale=alt.Scale(domain=["Caso base"], range=[ROJO])),
        tooltip=tip)
    cero2 = alt.Chart(pd.DataFrame({"u": [0]})).mark_rule(color="#c9d1da").encode(y="u:Q")
    st.altair_chart(config((area + cero2 + borde_hi + borde_lo + linea_b + puntos_b).properties(height=300)),
                    width="stretch")


# =====================================================================
# Fila 2: tarjetas de KPIs de la alternativa elegida
# =====================================================================
def kpi(lbl, val, color, sub="", punto=None):
    dot = f'<div class="dot" style="background:{punto}"></div>' if punto else ""
    sub_html = f'<div class="sub">{sub}</div>' if sub else ""
    return (f'<div class="kpi"><div class="lbl" style="color:{color}">{lbl}</div>'
            f'<div class="val" style="color:{color}">{val}</div>{sub_html}{dot}</div>')


b, lo_, hi_ = base.loc[alt_sel], bajo.loc[alt_sel], alto.loc[alt_sel]
color_vp = VERDE if b["Valor Público"] > 0 else ROJO
color_rbc = VERDE if b["RBC"] > 1 else ROJO
rango_vp = f"{nombre_var} {desde:+d} %: {plata(lo_['Valor Público'])} · {hasta:+d} %: {plata(hi_['Valor Público'])}"
rango_rbc = f"{nombre_var} {desde:+d} %: {miles(lo_['RBC'], 3)} · {hasta:+d} %: {miles(hi_['RBC'], 3)}"

f2a, f2b = st.columns(2, gap="medium")
with f2a, st.container(key="card_kpi1"):
    card_titulo(f"Resultado · {alt_sel}")
    st.markdown('<div class="kpis">'
                + kpi("Valor Público", plata(b["Valor Público"]), color_vp, rango_vp, color_vp)
                + kpi("RBC (beneficio / costo)", miles(b["RBC"], 3), color_rbc, rango_rbc, color_rbc)
                + kpi("Total beneficios", plata(b["Beneficios"]), AZUL, punto=AZUL)
                + kpi("Total costos", plata(b["Costos"]), SLATE, punto=GRIS)
                + "</div>", unsafe_allow_html=True)

with f2b, st.container(key="card_kpi2"):
    card_titulo(f"Montos por componente · {alt_sel}")
    st.markdown('<div class="kpis">'
                + kpi("Ingresos directos", plata(b["Ingresos"]), AZUL, punto=AZUL_CLARO)
                + kpi("CAPEX · Inversión inicial", plata(b["CAPEX"]), AMARILLO, punto=AMARILLO)
                + kpi("OPEX · Operación", plata(b["OPEX"]), SLATE, punto=SLATE)
                + kpi("Riesgos", plata(b["Riesgos"]), ROJO, punto=ROJO)
                + "</div>", unsafe_allow_html=True)

# =====================================================================
# Fila 3: tabla resumen
# =====================================================================
with st.container(key="card_tabla"):
    card_titulo("Resumen por alternativa")
    tabla = pd.DataFrame({
        "Ingresos": base["Ingresos"].map(plata),
        "Beneficios": base["Beneficios"].map(plata),
        "Costos": base["Costos"].map(plata),
        "Riesgos": base["Riesgos"].map(plata),
        "Valor Público": base["Valor Público"].map(plata),
        "RBC": base["RBC"].map(lambda v: miles(v, 3)),
        f"Valor Público {nombre_var} {desde:+d} %": bajo["Valor Público"].map(plata),
        f"Valor Público {nombre_var} {hasta:+d} %": alto["Valor Público"].map(plata),
        "¿Se justifica?": ["✅ Sí" if v > 0 else "❌ No" for v in base["Valor Público"]],
    })
    st.dataframe(tabla, width="stretch")

st.caption("Fuente: hojas Valor Publico, RBC y Sensibilidad del caso económico INALDE. "
           "Valor Público = Beneficios − Costos − Riesgos. Montos en miles de millones de pesos.")

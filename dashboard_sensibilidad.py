"""Dashboard económico INALDE: variables de la hoja Valor Público y sensibilidad.

Muestra las 11 variables de la hoja 'Valor Publico' por alternativa y recalcula el
Valor Público y la RBC cuando una de ellas sube o baja un porcentaje, con la lógica
de las hojas 'Valor Publico', 'RBC' y 'Sensibilidad' del caso económico.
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
AZUL = "#1f7bf2"
ROJO = "#e8222e"
VERDE = "#11b33a"

# Variables de la hoja Valor Público, en el orden del Excel, con su color fijo
LOTE = "Beneficios del Lote-Implantación"
INGRESOS = "Ingresos directos del proyecto"
EVITADOS = "Costos evitados (cuentan como beneficio)"
CUALITATIVOS = "Beneficios cualitativos"
T_BENEFICIOS = "TOTAL BENEFICIOS"
CAPEX = "CAPEX — Inversión inicial"
OPEX = "Ciclo de vida y OPEX — Operación anual"
AMB_SOC = "Costos Ambientales y Sociales"
T_COSTOS = "TOTAL COSTOS"
T_RIESGOS = "TOTAL RIESGOS"
VP = "VALOR PÚBLICO"
VARIABLES = {
    LOTE: "#9dc8f7", INGRESOS: "#519ced", EVITADOS: "#00b894", CUALITATIVOS: "#7fd6c2",
    T_BENEFICIOS: "#1757ac", CAPEX: "#f2a600", OPEX: "#f47230", AMB_SOC: "#d9b48a",
    T_COSTOS: "#8a9bab", T_RIESGOS: "#ec4647", VP: NAVY,
}
# Las que se pueden mover en la sensibilidad (todas menos el resultado)
MOVIBLES = [v for v in VARIABLES if v != VP]
POR_DEFECTO = [INGRESOS, T_BENEFICIOS, CAPEX, OPEX, T_COSTOS, T_RIESGOS, VP]


@st.cache_data
def cargar(version):        # "version" = fecha de modificación del Excel: si cambia, se recarga
    return pd.read_excel(XLSX, sheet_name="Componentes").set_index("Alternativa")


def calcular(d, mover=None, pct=0.0):
    """Las 11 variables más la RBC, con la variable `mover` cambiada en `pct` (0.10 = +10 %).

    TOTAL BENEFICIOS = (Lote + Ingresos + Costos evitados) × Beneficios cualitativos
    TOTAL COSTOS     = CAPEX + OPEX + Costos ambientales y sociales
    VALOR PÚBLICO    = Beneficios − Costos − Riesgos
    RBC              = Beneficios / (Costos + Riesgos)
    """
    f = {v: 1 + pct if v == mover else 1.0 for v in MOVIBLES}
    lote = d["Beneficios_Lote"] * f[LOTE]
    ing = d["Ingresos"] * f[INGRESOS]
    evit = d["Costos_Evitados"] * f[EVITADOS]
    cual = d["Factor_Cualitativo"] * f[CUALITATIVOS]
    ben = (lote + ing + evit) * cual * f[T_BENEFICIOS]
    capex = d["CAPEX"] * f[CAPEX]
    opex = d["OPEX"] * f[OPEX]
    amb = d["Costos_Amb_Soc"] * f[AMB_SOC]
    cos = (capex + opex + amb) * f[T_COSTOS]
    rie = d["Riesgos"] * f[T_RIESGOS]
    return pd.DataFrame({
        LOTE: lote, INGRESOS: ing, EVITADOS: evit, CUALITATIVOS: cual, T_BENEFICIOS: ben,
        CAPEX: capex, OPEX: opex, AMB_SOC: amb, T_COSTOS: cos, T_RIESGOS: rie,
        VP: ben - cos - rie, "RBC": ben / (cos + rie),
        # Aporte en $ del factor cualitativo, para poder graficarlo junto a las demás
        "aporte_cual": (lote + ing + evit) * (cual - 1),
    })


def miles(v, dec=1):
    return f"{v:,.{dec}f}".replace(",", "X").replace(".", ",").replace("X", ".")


def plata(v):
    return f"$ {miles(v / MIL_MILLONES)} mil M"


def valor_txt(var, fila):
    """Texto de una variable: el factor cualitativo se muestra como factor y su aporte en $."""
    if var == CUALITATIVOS:
        return f"× {miles(fila[CUALITATIVOS], 3)} ({plata(fila['aporte_cual'])})"
    return plata(fila[var])


def valor_graf(var, fila):
    return fila["aporte_cual"] if var == CUALITATIVOS else fila[var]


def corto(nombre):
    return nombre.replace("Alternativa ", "Alt. ")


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
.kpis.tres {{ grid-template-columns:1fr 1fr 1fr; }}
.kpi {{ padding:1rem 1.3rem; border:1px solid #e3e7ec; position:relative; min-height:5.6rem; }}
.kpi .lbl {{ font-size:.86rem; padding-right:2rem; }}
.kpi .val {{ font-size:1.9rem; line-height:1.15; font-weight:400; }}
.kpis.tres .val {{ font-size:1.45rem; }}
.kpi .sub {{ font-size:.76rem; color:#8a96a3; padding-right:2rem; }}
.kpi .dot {{ position:absolute; right:1.1rem; top:1.1rem; width:1.2rem; height:1.2rem; border-radius:50%; }}
</style>
""", unsafe_allow_html=True)

st.markdown(
    '<div class="topbar"><div class="marca">INALDE <span>· Caso económico</span></div>'
    '<div class="nav"><b>Dashboard</b></div></div>',
    unsafe_allow_html=True,
)

# =====================================================================
# Controles: título + filtros de selección
# =====================================================================
c_izq, c_centro, c_der = st.columns([1.3, 1.4, 1.3], vertical_alignment="center")
with c_izq:
    alt_sel = st.selectbox("Alternativa de las tarjetas", ALTERNATIVAS, index=ALTERNATIVAS.index("Alternativa 1.2"))
with c_centro:
    hora = datetime.fromtimestamp(XLSX.stat().st_mtime).strftime("%d/%m/%Y %H:%M")
    st.markdown(f'<div class="titulo"><h2>Dashboard</h2><p>Datos actualizados {hora}</p></div>',
                unsafe_allow_html=True)
with c_der:
    v1, v2 = st.columns([1.3, 1.3])
    var_mov = v1.selectbox("Variable a sensibilizar", MOVIBLES, index=MOVIBLES.index(CAPEX))
    desde, hasta = v2.slider("Rango de variación", -50, 50, (-10, 10), step=1, format="%d %%")

with st.container(key="card_filtros"):
    fa, fb = st.columns([1, 2])
    elegidas = fa.multiselect("Alternativas", ALTERNATIVAS, default=ALTERNATIVAS)
    variables = fb.multiselect("Variables a graficar", list(VARIABLES), default=POR_DEFECTO)
if not elegidas or not variables:
    st.info("Elige al menos una alternativa y una variable.")
    st.stop()
variables = [v for v in VARIABLES if v in variables]        # siempre en el orden de la hoja
elegidas = [a for a in ALTERNATIVAS if a in elegidas]

d = datos.loc[elegidas]
base = calcular(d)
bajo = calcular(d, var_mov, desde / 100)
alto = calcular(d, var_mov, hasta / 100)
orden_alt = [corto(a) for a in elegidas]
corto_mov = var_mov.split(" — ")[0].split(" (")[0]


def config(chart):
    return chart.configure_view(stroke=None).configure_axis(
        grid=True, gridColor="#eef1f4", domain=False, tickColor="#eef1f4",
        labelColor="#8a96a3", titleColor="#8a96a3", labelFontSize=11, titleFontSize=11,
    ).configure_legend(labelColor=SLATE, labelFontSize=11, symbolSize=90, orient="top", title=None,
                       columns=3, labelLimit=0)


def card_titulo(txt):
    st.markdown(f'<div class="card-titulo">{txt}</div>', unsafe_allow_html=True)


# =====================================================================
# Fila 1: variables por alternativa + Valor Público con sensibilidad
# =====================================================================
f1a, f1b = st.columns([1.25, 1], gap="medium")

with f1a, st.container(key="card_barras"):
    card_titulo("Variables de Valor Público por alternativa")
    filas = [{"Alternativa": a, "Alt": corto(a), "Variable": v,
              "y": valor_graf(v, base.loc[a]) / MIL_MILLONES, "texto": valor_txt(v, base.loc[a])}
             for a in elegidas for v in variables]
    largo = pd.DataFrame(filas)
    escala = alt.Scale(domain=variables, range=[VARIABLES[v] for v in variables])
    # Barras pegadas dentro de cada alternativa: el grupo ocupa todo su espacio y solo hay aire entre alternativas
    barras = alt.Chart(largo).mark_bar(cornerRadiusTopLeft=2, cornerRadiusTopRight=2).encode(
        x=alt.X("Alt:N", sort=orden_alt, title=None, axis=alt.Axis(labelAngle=0, grid=False),
                scale=alt.Scale(paddingInner=0.3, paddingOuter=0.15)),
        xOffset=alt.XOffset("Variable:N", sort=variables, scale=alt.Scale(paddingInner=0.06)),
        y=alt.Y("y:Q", title="Miles de millones $"),
        color=alt.Color("Variable:N", scale=escala, sort=variables),
        tooltip=[alt.Tooltip("Alternativa:N"), alt.Tooltip("Variable:N"), alt.Tooltip("texto:N", title="Valor")],
    )
    cero = alt.Chart(pd.DataFrame({"u": [0]})).mark_rule(color="#c9d1da").encode(y="u:Q")
    st.altair_chart(config((barras + cero).properties(height=330)), width="stretch")
    if CUALITATIVOS in variables:
        st.caption("Beneficios cualitativos es un factor multiplicador; en la gráfica se muestra su aporte en pesos.")

with f1b, st.container(key="card_sens"):
    card_titulo(f"Valor Público con {corto_mov} de {desde:+d} % a {hasta:+d} %")
    banda = pd.DataFrame({
        "Alt": orden_alt, "Alternativa": elegidas,
        "lo": [min(a, b) / MIL_MILLONES for a, b in zip(bajo[VP], alto[VP])],
        "hi": [max(a, b) / MIL_MILLONES for a, b in zip(bajo[VP], alto[VP])],
        "base": base[VP].values / MIL_MILLONES,
        "t_bajo": bajo[VP].map(plata).values, "t_base": base[VP].map(plata).values,
        "t_alto": alto[VP].map(plata).values,
        "Serie": "Caso base",
    })
    eje_x2 = alt.X("Alt:N", sort=orden_alt, title=None, axis=alt.Axis(labelAngle=0, grid=False))
    tip = [alt.Tooltip("Alternativa:N"), alt.Tooltip("t_bajo:N", title=f"{corto_mov} {desde:+d} %"),
           alt.Tooltip("t_base:N", title="Caso base"), alt.Tooltip("t_alto:N", title=f"{corto_mov} {hasta:+d} %")]
    curva = "monotone" if len(elegidas) > 2 else "linear"
    area = alt.Chart(banda).mark_area(color=ROJO, opacity=.13, interpolate=curva).encode(
        x=eje_x2, y=alt.Y("lo:Q", title="Miles de millones $"), y2="hi:Q")
    bordes = [alt.Chart(banda).mark_line(color=ROJO, strokeWidth=1, strokeDash=[3, 3], interpolate=curva).encode(
        x=eje_x2, y=f"{c}:Q") for c in ("lo", "hi")]
    linea_b = alt.Chart(banda).mark_line(color=ROJO, strokeWidth=1.8, interpolate=curva).encode(x=eje_x2, y="base:Q")
    puntos_b = alt.Chart(banda).mark_circle(size=70, opacity=1).encode(
        x=eje_x2, y="base:Q", color=alt.Color("Serie:N", scale=alt.Scale(domain=["Caso base"], range=[ROJO])),
        tooltip=tip)
    cero2 = alt.Chart(pd.DataFrame({"u": [0]})).mark_rule(color="#c9d1da").encode(y="u:Q")
    st.altair_chart(config((area + cero2 + bordes[0] + bordes[1] + linea_b + puntos_b).properties(height=330)),
                    width="stretch")


# =====================================================================
# Fila 2: tarjetas de la alternativa elegida
# =====================================================================
def kpi(lbl, val, color, sub="", punto=None):
    dot = f'<div class="dot" style="background:{punto}"></div>' if punto else ""
    sub_html = f'<div class="sub">{sub}</div>' if sub else ""
    return (f'<div class="kpi"><div class="lbl" style="color:{color}">{lbl}</div>'
            f'<div class="val" style="color:{color}">{val}</div>{sub_html}{dot}</div>')


full = calcular(datos)
full_bajo = calcular(datos, var_mov, desde / 100)
full_alto = calcular(datos, var_mov, hasta / 100)
b, lo_, hi_ = full.loc[alt_sel], full_bajo.loc[alt_sel], full_alto.loc[alt_sel]
color_vp = VERDE if b[VP] > 0 else ROJO
color_rbc = VERDE if b["RBC"] > 1 else ROJO
rango_vp = f"{corto_mov} {desde:+d} %: {plata(lo_[VP])} · {hasta:+d} %: {plata(hi_[VP])}"
rango_rbc = f"{corto_mov} {desde:+d} %: {miles(lo_['RBC'], 3)} · {hasta:+d} %: {miles(hi_['RBC'], 3)}"

f2a, f2b = st.columns([1, 1.25], gap="medium")
with f2a, st.container(key="card_kpi1"):
    card_titulo(f"Resultado · {alt_sel}")
    st.markdown('<div class="kpis">'
                + kpi("Valor Público", plata(b[VP]), color_vp, rango_vp, color_vp)
                + kpi("RBC (beneficio / costo)", miles(b["RBC"], 3), color_rbc, rango_rbc, color_rbc)
                + kpi("Total beneficios", plata(b[T_BENEFICIOS]), VARIABLES[T_BENEFICIOS], punto=VARIABLES[T_BENEFICIOS])
                + kpi("Total costos + riesgos", plata(b[T_COSTOS] + b[T_RIESGOS]), SLATE, punto=VARIABLES[T_COSTOS])
                + "</div>", unsafe_allow_html=True)

with f2b, st.container(key="card_kpi2"):
    card_titulo(f"Variables seleccionadas · {alt_sel}")
    st.markdown('<div class="kpis tres">'
                + "".join(kpi(v, valor_txt(v, b), INK, punto=VARIABLES[v]) for v in variables)
                + "</div>", unsafe_allow_html=True)

# =====================================================================
# Fila 3: la hoja Valor Público (variables × alternativas)
# =====================================================================
with st.container(key="card_tabla"):
    card_titulo("Hoja Valor Público")
    hoja = pd.DataFrame({corto(a): [valor_txt(v, base.loc[a]) for v in variables] for a in elegidas},
                        index=variables)
    hoja.index.name = "Concepto"
    st.dataframe(hoja, width="stretch")

st.caption("Fuente: hojas Valor Publico, RBC y Sensibilidad del caso económico INALDE. "
           "Valor Público = Total beneficios − Total costos − Total riesgos. Montos en miles de millones de pesos.")

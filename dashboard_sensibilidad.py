"""Dashboard de Análisis de Sensibilidad · INALDE.

Recalcula el Valor Público y la RBC de cada alternativa cuando CAPEX, OPEX, Ingresos
o Beneficios suben o bajan un porcentaje, con la misma lógica de las hojas
'Valor Publico', 'RBC' y 'Sensibilidad' del caso económico.
"""
from pathlib import Path

import altair as alt
import numpy as np
import pandas as pd
import streamlit as st

st.set_page_config(page_title="Sensibilidad INALDE", layout="wide")

XLSX = str(Path(__file__).parent / "Datos_Sensibilidad_INALDE.xlsx")
NAVY = "#14146e"
GRIS = "#9c9c9c"
BAJA, SUBE = "#257de0", "#f47230"          # extremo inferior / superior del rango
SERIES = ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac", "#008a17", "#6a4ce2", "#ec4647"]
MIL_MILLONES = 1e9

VARIABLES = {                               # nombre en pantalla -> clave interna
    "CAPEX (inversión inicial)": "capex",
    "OPEX (operación anual)": "opex",
    "Ingresos directos": "ingresos",
    "Beneficios totales": "beneficios",
}
INDICADORES = ["Valor Público", "RBC"]


@st.cache_data
def cargar(version):        # "version" = fecha de modificación del Excel: si cambia, se recarga
    return pd.read_excel(XLSX, sheet_name="Componentes").set_index("Alternativa")


def calcular(d, capex=0.0, opex=0.0, ingresos=0.0, beneficios=0.0):
    """Valor Público y RBC con variaciones en fracción (0.10 = +10 %).

    TOTAL BENEFICIOS = (Lote + Ingresos + Costos evitados) × Factor cualitativo
    TOTAL COSTOS     = CAPEX + OPEX + Costos ambientales y sociales
    VALOR PÚBLICO    = Beneficios − Costos − Riesgos
    RBC              = Beneficios / (Costos + Riesgos)
    """
    ben = (d["Beneficios_Lote"] + d["Ingresos"] * (1 + ingresos) + d["Costos_Evitados"]) \
        * d["Factor_Cualitativo"] * (1 + beneficios)
    cos = d["CAPEX"] * (1 + capex) + d["OPEX"] * (1 + opex) + d["Costos_Amb_Soc"]
    return pd.DataFrame({"Valor Público": ben - cos - d["Riesgos"], "RBC": ben / (cos + d["Riesgos"])})


def fmt_vp(v):
    return f"$ {v / MIL_MILLONES:,.1f} mil M".replace(",", "X").replace(".", ",").replace("X", ".")


def fmt_rbc(v):
    return f"{v:.3f}".replace(".", ",")


def fmt_pct(p):
    return f"{p:+d} %"


datos = cargar(Path(XLSX).stat().st_mtime)
ALTERNATIVAS = list(datos.index)
COLOR = alt.Scale(domain=ALTERNATIVAS, range=SERIES[: len(ALTERNATIVAS)])   # el color sigue a la alternativa

st.markdown(
    f"""<style>
    .stApp {{ background:#f9f9f9; }}
    h1 {{ color:{NAVY}; }}
    div[data-testid="stMetricValue"] {{ font-size:1.4rem; }}
    </style>""",
    unsafe_allow_html=True,
)
st.title("Análisis de Sensibilidad · INALDE")
st.caption("Cómo cambian el Valor Público y la RBC de cada alternativa cuando una variable sube o baja.")

# ---------- Filtros globales (una sola fila) ----------
f1, f2 = st.columns([1, 3])
with f1:
    indicador = st.segmented_control("Indicador", INDICADORES, default="Valor Público", key="ind") or "Valor Público"
with f2:
    elegidas = st.multiselect("Alternativas a comparar", ALTERNATIVAS, default=ALTERNATIVAS)
if not elegidas:
    st.info("Elige al menos una alternativa.")
    st.stop()

es_vp = indicador == "Valor Público"
escala = MIL_MILLONES if es_vp else 1
umbral = 0 if es_vp else 1                          # VP > 0 y RBC > 1 = la alternativa se justifica
titulo_y = "Valor Público (miles de millones $)" if es_vp else "RBC (beneficio / costo)"
fmt = fmt_vp if es_vp else fmt_rbc
d = datos.loc[elegidas]
base = calcular(d)



tab1, tab2 = st.tabs(["Sensibilidad por variable", "Simulador combinado"])

# =====================================================================
# 1) Una variable, un rango de % (desde / hasta)
# =====================================================================
with tab1:
    c1, c2 = st.columns([1, 2])
    with c1:
        nombre_var = st.selectbox("Variable que se mueve", list(VARIABLES))
    with c2:
        desde, hasta = st.slider("Rango de variación (%)", -50, 50, (-10, 10), step=1,
                                 help="Desde cuánto baja hasta cuánto sube la variable elegida.")
    var = VARIABLES[nombre_var]

    bajo = calcular(d, **{var: desde / 100})
    alto = calcular(d, **{var: hasta / 100})

    # --- Curva: indicador vs % de variación, una línea por alternativa ---
    paso = max(1, (hasta - desde) // 40)
    pasos = sorted(set(range(desde, hasta + 1, paso)) | {desde, hasta} | ({0} if desde <= 0 <= hasta else set()))
    curva = pd.concat(
        [calcular(d, **{var: p / 100})[indicador].rename("valor").reset_index().assign(pct=int(p)) for p in pasos]
    )
    curva["y"] = curva["valor"] / escala
    curva["texto"] = curva["valor"].map(fmt)
    curva["pct_txt"] = curva["pct"].map(fmt_pct)

    eje_x = alt.X("pct:Q", title=f"Variación de {nombre_var} (%)", scale=alt.Scale(domain=[desde, hasta], nice=False))
    hover = alt.selection_point(fields=["pct"], nearest=True, on="pointerover", empty=False, clear="pointerout")
    lineas = alt.Chart(curva).mark_line(strokeWidth=2).encode(
        x=eje_x,
        y=alt.Y("y:Q", title=titulo_y),
        color=alt.Color("Alternativa:N", scale=COLOR, legend=alt.Legend(orient="top", title=None, columns=3, labelLimit=0)),
    )
    puntos = alt.Chart(curva).mark_point(filled=True, size=70).encode(
        x="pct:Q", y="y:Q", color=alt.Color("Alternativa:N", scale=COLOR, legend=None),
        opacity=alt.condition(hover, alt.value(1), alt.value(0)),
        tooltip=[alt.Tooltip("Alternativa:N"), alt.Tooltip("pct_txt:N", title="Variación"),
                 alt.Tooltip("texto:N", title=indicador)],
    ).add_params(hover)
    cruz = alt.Chart(curva).mark_rule(color="#666666").encode(x="pct:Q").transform_filter(hover)
    linea_umbral = alt.Chart(pd.DataFrame({"u": [umbral / escala]})).mark_rule(
        color="#666666", strokeDash=[4, 4]).encode(y="u:Q")
    graf_curva = (linea_umbral + lineas + cruz + puntos).properties(
        height=380, title=f"{indicador} según la variación de {nombre_var}"
    ).configure_view(stroke=None).configure_axis(gridColor="#ececec", labelColor="#666666", titleColor="#666666")

    # --- Rango por alternativa: desde (azul) — base (gris) — hasta (naranja) ---
    rango = pd.DataFrame({
        "Alternativa": elegidas,
        "bajo": bajo[indicador].values / escala, "base": base[indicador].values / escala,
        "alto": alto[indicador].values / escala,
        "t_bajo": bajo[indicador].map(fmt).values, "t_base": base[indicador].map(fmt).values,
        "t_alto": alto[indicador].map(fmt).values,
    })
    largo = rango.melt(id_vars=["Alternativa"], value_vars=["bajo", "base", "alto"], var_name="punto", value_name="v")
    nombres_punto = {"bajo": f"Con {fmt_pct(desde)}", "base": "Caso base", "alto": f"Con {fmt_pct(hasta)}"}
    largo["Punto"] = largo["punto"].map(nombres_punto)
    largo["texto"] = [fmt(v * escala) for v in largo["v"]]
    eje_alt = alt.Y("Alternativa:N", title=None, sort=elegidas)
    barra = alt.Chart(rango).mark_rule(strokeWidth=3, color="#cfcfcf").encode(y=eje_alt, x="bajo:Q", x2="alto:Q")
    marcas = alt.Chart(largo).mark_circle(size=140, stroke="#ffffff", strokeWidth=2, opacity=1).encode(
        y=eje_alt, x=alt.X("v:Q", title=titulo_y),
        color=alt.Color("Punto:N", scale=alt.Scale(domain=list(nombres_punto.values()), range=[BAJA, GRIS, SUBE]),
                        legend=alt.Legend(orient="top", title=None)),
        tooltip=[alt.Tooltip("Alternativa:N"), alt.Tooltip("Punto:N"), alt.Tooltip("texto:N", title=indicador)],
    )
    umbral_v = alt.Chart(pd.DataFrame({"u": [umbral / escala]})).mark_rule(
        color="#666666", strokeDash=[4, 4]).encode(x="u:Q")
    graf_rango = (umbral_v + barra + marcas).properties(
        height=60 + 46 * len(elegidas), title="Rango de resultados por alternativa"
    ).configure_view(stroke=None).configure_axis(gridColor="#ececec", labelColor="#666666", titleColor="#666666")

    g1, g2 = st.columns([3, 2])
    with g1:
        st.altair_chart(graf_curva, width="stretch")
    with g2:
        st.altair_chart(graf_rango, width="stretch")

    # --- Tabla ---
    tabla = pd.DataFrame({
        f"{indicador} con {fmt_pct(desde)}": bajo[indicador].map(fmt),
        "Caso base": base[indicador].map(fmt),
        f"{indicador} con {fmt_pct(hasta)}": alto[indicador].map(fmt),
        "Se justifica en todo el rango": np.where(
            (np.minimum(bajo[indicador], alto[indicador]) > umbral), "✅ Sí",
            np.where(np.maximum(bajo[indicador], alto[indicador]) > umbral, "⚠️ Depende", "❌ No")),
    })
    st.dataframe(tabla, width="stretch")
    st.caption("Línea punteada: Valor Público = 0 o RBC = 1. Por encima, los beneficios superan a los costos y riesgos.")

# =====================================================================
# 2) Todas las variables a la vez
# =====================================================================
with tab2:
    st.markdown("Mueve varias variables al mismo tiempo para armar un escenario propio.")
    s = st.columns(4)
    mov = {}
    for col, (nombre, clave) in zip(s, VARIABLES.items()):
        with col:
            mov[clave] = st.slider(nombre, -50, 50, 0, step=1, format="%d %%", key=f"sim_{clave}") / 100
    sim = calcular(d, **mov)

    comp = pd.DataFrame({"Alternativa": elegidas, "Caso base": base[indicador].values,
                         "Escenario simulado": sim[indicador].values})
    larga = comp.melt(id_vars="Alternativa", var_name="Caso", value_name="valor")
    larga["y"] = larga["valor"] / escala
    larga["texto"] = larga["valor"].map(fmt)
    barras = alt.Chart(larga).mark_bar(cornerRadiusEnd=4, size=18).encode(
        x=alt.X("Alternativa:N", title=None, sort=elegidas, axis=alt.Axis(labelAngle=0)),
        xOffset=alt.XOffset("Caso:N", sort=["Caso base", "Escenario simulado"]),
        y=alt.Y("y:Q", title=titulo_y),
        color=alt.Color("Caso:N", scale=alt.Scale(domain=["Caso base", "Escenario simulado"], range=[GRIS, NAVY]),
                        legend=alt.Legend(orient="top", title=None)),
        tooltip=[alt.Tooltip("Alternativa:N"), alt.Tooltip("Caso:N"), alt.Tooltip("texto:N", title=indicador)],
    )
    linea0 = alt.Chart(pd.DataFrame({"u": [umbral / escala]})).mark_rule(
        color="#666666", strokeDash=[4, 4]).encode(y="u:Q")
    st.altair_chart((barras + linea0).properties(height=400, title=f"{indicador}: caso base vs escenario simulado")
                    .configure_view(stroke=None)
                    .configure_axis(gridColor="#ececec", labelColor="#666666", titleColor="#666666"),
                    width="stretch")

    mejor = sim[indicador].idxmax()
    m1, m2, m3 = st.columns(3)
    m1.metric("Mejor alternativa en el escenario", mejor, fmt(sim.loc[mejor, indicador]))
    m2.metric("Alternativas que se justifican", f"{int((sim[indicador] > umbral).sum())} de {len(sim)}",
              f"{int((sim[indicador] > umbral).sum()) - int((base[indicador] > umbral).sum()):+d} vs base")
    m3.metric("Mejor alternativa en caso base", base[indicador].idxmax(), fmt(base[indicador].max()),
              delta_color="off")

    st.dataframe(pd.DataFrame({
        "Valor Público base": base["Valor Público"].map(fmt_vp),
        "Valor Público simulado": sim["Valor Público"].map(fmt_vp),
        "RBC base": base["RBC"].map(fmt_rbc),
        "RBC simulada": sim["RBC"].map(fmt_rbc),
        "¿Se justifica?": np.where(sim["RBC"] > 1, "✅ Sí", "❌ No"),
    }), width="stretch")

st.caption("Fuente: hojas Valor Publico, RBC y Sensibilidad del caso económico INALDE "
           "(archivo Datos_Sensibilidad_INALDE.xlsx).")

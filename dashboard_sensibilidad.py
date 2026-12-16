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

ROJO = "#dc3c3d"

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


def pct_es(v):
    return f"{v * 100:.1f} %".replace(".", ",")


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



tab1, tab2, tab3 = st.tabs(["Sensibilidad por variable", "Simulador combinado", "Análisis Valor Público"])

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

# =====================================================================
# 3) Análisis de la hoja Valor Público (caso base)
# =====================================================================
with tab3:
    st.markdown("Qué explica el Valor Público de cada alternativa: **Beneficios − Costos − Riesgos**.")
    ajuste = (d["Beneficios_Lote"] + d["Ingresos"] + d["Costos_Evitados"]) * (d["Factor_Cualitativo"] - 1)
    tot_ben = d["Beneficios_Lote"] + d["Ingresos"] + d["Costos_Evitados"] + ajuste
    tot_cos = d["CAPEX"] + d["OPEX"] + d["Costos_Amb_Soc"]
    vp = tot_ben - tot_cos - d["Riesgos"]

    # --- KPIs ---
    k1, k2, k3, k4 = st.columns(4)
    k1.metric(f"Mayor Valor Público · {vp.idxmax()}", fmt_vp(vp.max()))
    k2.metric(f"Menor Valor Público · {vp.idxmin()}", fmt_vp(vp.min()))
    k3.metric("Alternativas con Valor Público positivo", f"{int((vp > 0).sum())} de {len(vp)}")
    k4.metric("Diferencia entre la mejor y la peor", fmt_vp(vp.max() - vp.min()))

    ejes = dict(gridColor="#ececec", labelColor="#666666", titleColor="#666666")

    # --- Ranking ---
    rk = vp.rename("vp").reset_index()
    rk["y"] = rk["vp"] / MIL_MILLONES
    rk["texto"] = rk["vp"].map(fmt_vp)
    rk["signo"] = np.where(rk["vp"] >= 0, "Positivo", "Negativo")
    orden = list(rk.sort_values("vp", ascending=False)["Alternativa"])
    eje_rk = alt.Y("Alternativa:N", sort=orden, title=None)
    barras_rk = alt.Chart(rk).mark_bar(cornerRadiusEnd=4, size=22).encode(
        y=eje_rk, x=alt.X("y:Q", title="Valor Público (miles de millones $)"),
        color=alt.Color("signo:N", scale=alt.Scale(domain=["Positivo", "Negativo"], range=[NAVY, ROJO]), legend=None),
        tooltip=[alt.Tooltip("Alternativa:N"), alt.Tooltip("texto:N", title="Valor Público")],
    )
    graf_rk = (barras_rk + alt.Chart(pd.DataFrame({"u": [0]})).mark_rule(color="#666666").encode(x="u:Q")).properties(
        height=60 + 40 * len(rk), title="Ranking de Valor Público")

    # --- Beneficios vs costos vs riesgos ---
    bloques = pd.DataFrame({"Alternativa": d.index, "Total beneficios": tot_ben.values,
                            "Total costos": tot_cos.values, "Total riesgos": d["Riesgos"].values})
    bl = bloques.melt(id_vars="Alternativa", var_name="Concepto", value_name="valor")
    bl["y"] = bl["valor"] / MIL_MILLONES
    bl["texto"] = bl["valor"].map(fmt_vp)
    conceptos = ["Total beneficios", "Total costos", "Total riesgos"]
    graf_bl = alt.Chart(bl).mark_bar(cornerRadiusEnd=4, size=14).encode(
        x=alt.X("Alternativa:N", sort=elegidas, title=None, axis=alt.Axis(labelAngle=0)),
        xOffset=alt.XOffset("Concepto:N", sort=conceptos),
        y=alt.Y("y:Q", title="Miles de millones $"),
        color=alt.Color("Concepto:N", scale=alt.Scale(domain=conceptos, range=[SERIES[0], SERIES[1], SERIES[2]]),
                        legend=alt.Legend(orient="top", title=None)),
        tooltip=[alt.Tooltip("Alternativa:N"), alt.Tooltip("Concepto:N"), alt.Tooltip("texto:N", title="Valor")],
    ).properties(height=60 + 40 * len(rk), title="Beneficios, costos y riesgos")

    g1, g2 = st.columns(2)
    with g1:
        st.altair_chart(graf_rk.configure_view(stroke=None).configure_axis(**ejes), width="stretch")
    with g2:
        st.altair_chart(graf_bl.configure_view(stroke=None).configure_axis(**ejes), width="stretch")

    # --- Cascada de una alternativa ---
    st.markdown("#### De dónde sale el Valor Público")
    alt_sel = st.selectbox("Alternativa", list(d.index), index=list(d.index).index(vp.idxmax()), key="cascada")
    f = d.loc[alt_sel]
    pasos_c = [
        ("Beneficios del lote", f["Beneficios_Lote"]), ("Ingresos directos", f["Ingresos"]),
        ("Costos evitados", f["Costos_Evitados"]), ("Ajuste cualitativo", ajuste[alt_sel]),
        ("CAPEX", -f["CAPEX"]), ("OPEX", -f["OPEX"]), ("Costos amb. y sociales", -f["Costos_Amb_Soc"]),
        ("Riesgos", -f["Riesgos"]),
    ]
    filas, acum = [], 0.0
    for nombre, v in pasos_c:
        filas.append({"Paso": nombre, "ini": acum, "fin": acum + v, "valor": v,
                      "Tipo": "Suma" if v >= 0 else "Resta"})
        acum += v
    filas.append({"Paso": "Valor Público", "ini": 0.0, "fin": acum, "valor": acum, "Tipo": "Resultado"})
    cas = pd.DataFrame(filas)
    cas[["ini", "fin"]] = cas[["ini", "fin"]] / MIL_MILLONES
    cas["texto"] = cas["valor"].map(fmt_vp)
    orden_c = list(cas["Paso"])
    graf_cas = alt.Chart(cas).mark_bar(size=34).encode(
        x=alt.X("Paso:N", sort=orden_c, title=None, axis=alt.Axis(labelAngle=0, labelLimit=120)),
        y=alt.Y("ini:Q", title="Miles de millones $"), y2="fin:Q",
        color=alt.Color("Tipo:N", scale=alt.Scale(domain=["Suma", "Resta", "Resultado"], range=[SERIES[2], SERIES[1], NAVY]),
                        legend=alt.Legend(orient="top", title=None)),
        tooltip=[alt.Tooltip("Paso:N"), alt.Tooltip("texto:N", title="Valor")],
    )
    txt_cas = alt.Chart(cas).mark_text(dy=-8, fontSize=11, color="#191919").encode(
        x=alt.X("Paso:N", sort=orden_c), y="tope:Q", text="texto:N"
    ).transform_calculate(tope="max(datum.ini, datum.fin)")
    st.altair_chart((graf_cas + txt_cas).properties(height=380, title=f"Cascada de Valor Público · {alt_sel}")
                    .configure_view(stroke=None).configure_axis(**ejes), width="stretch")

    # --- Peso de cada costo sobre los beneficios ---
    st.markdown("#### Peso de costos y riesgos sobre los beneficios")
    st.dataframe(pd.DataFrame({
        "CAPEX": (d["CAPEX"] / tot_ben).map(pct_es),
        "OPEX": (d["OPEX"] / tot_ben).map(pct_es),
        "Costos amb. y sociales": (d["Costos_Amb_Soc"] / tot_ben).map(pct_es),
        "Riesgos": (d["Riesgos"] / tot_ben).map(pct_es),
        "Margen (VP / beneficios)": (vp / tot_ben).map(pct_es),
    }), width="stretch")

    # --- Hoja completa ---
    with st.expander("Ver la hoja Valor Público completa"):
        hoja = pd.DataFrame({
            "Beneficios del lote": d["Beneficios_Lote"], "Ingresos directos": d["Ingresos"],
            "Costos evitados": d["Costos_Evitados"], "Ajuste cualitativo": ajuste,
            "TOTAL BENEFICIOS": tot_ben, "CAPEX": d["CAPEX"], "OPEX": d["OPEX"],
            "Costos amb. y sociales": d["Costos_Amb_Soc"], "TOTAL COSTOS": tot_cos,
            "TOTAL RIESGOS": d["Riesgos"], "VALOR PÚBLICO": vp,
        }).T
        st.dataframe(hoja.map(fmt_vp), width="stretch")
        st.caption(f"Factor de beneficios cualitativos: " + ", ".join(
            f"{a}: {v:.3f}".replace(".", ",") for a, v in d["Factor_Cualitativo"].items()))

st.caption("Fuente: hojas Valor Publico, RBC y Sensibilidad del caso económico INALDE "
           "(archivo Datos_Sensibilidad_INALDE.xlsx).")

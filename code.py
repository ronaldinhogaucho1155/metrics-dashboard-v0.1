import streamlit as st
import pandas as pd
import requests
import plotly.express as px
from datetime import datetime, timedelta
import random

st.set_page_config(page_title="Dashboard Comercial", layout="wide")
st.title("📊 Dashboard de Métricas Comerciales y Rentabilidad")

@st.cache_data
def cargar_datos_api():
    url = "https://dummyjson.com/products?limit=100"
    respuesta = requests.get(url, timeout=10)
    respuesta.raise_for_status()
    productos = respuesta.json()["products"]
    
    random.seed(42)  # Para que los datos simulados sean consistentes
    registros = []
    estados = ["Completada", "Completada", "Completada", "Pendiente", "Devuelta"]
    
    for p in productos:
        cantidad = random.randint(5, 60)
        precio_venta = p["price"]
        # Simulamos un costo de adquisición entre 50% y 75% del precio de venta
        costo_unitario = round(precio_venta * random.uniform(0.50, 0.75), 2)
        estado = random.choice(estados)
        fecha = datetime.now() - timedelta(days=random.randint(0, 90))
        
        ingresos = round(precio_venta * cantidad, 2) if estado != "Devuelta" else 0
        inversion = round(costo_unitario * cantidad, 2)
        perdida = inversion if estado == "Devuelta" else 0
        ganancia = round(ingresos - inversion, 2) if estado == "Completada" else -perdida

        registros.append({
            "ID": p["id"],
            "Producto": p["title"],
            "Categoría": p["category"].capitalize(),
            "Estado": estado,
            "Fecha": fecha.date(),
            "Unidades": cantidad,
            "Inversión ($)": inversion,
            "Ingresos ($)": ingresos,
            "Ganancia Neta ($)": ganancia,
            "Pérdida ($)": perdida
        })
    return pd.DataFrame(registros)

try:
    df = cargar_datos_api()
except Exception as e:
    st.error(f"Error al conectar con la API de productos: {e}")
    st.stop()

# --- BARRA LATERAL DE FILTROS ---
st.sidebar.header("Filtros de Negocio")

categorias = st.sidebar.multiselect(
    "Categoría:", options=df["Categoría"].unique(), default=df["Categoría"].unique()
)
estados = st.sidebar.multiselect(
    "Estado de operación:", options=df["Estado"].unique(), default=df["Estado"].unique()
)

fecha_min, fecha_max = df["Fecha"].min(), df["Fecha"].max()
rango_fechas = st.sidebar.date_input("Rango de fechas:", [fecha_min, fecha_max])

# Aplicar filtros
df_filtrado = df[
    (df["Categoría"].isin(categorias)) &
    (df["Estado"].isin(estados))
]

if len(rango_fechas) == 2:
    df_filtrado = df_filtrado[
        (df_filtrado["Fecha"] >= rango_fechas[0]) &
        (df_filtrado["Fecha"] <= rango_fechas[1])
    ]

# --- MÉTRICAS PRINCIPALES (KPIs) ---
col1, col2, col3, col4 = st.columns(4)

promedio_venta = df_filtrado["Ingresos ($)"].mean() if not df_filtrado.empty else 0
ganancia_total = df_filtrado["Ganancia Neta ($)"].sum()
perdida_total = df_filtrado["Pérdida ($)"].sum()
inversion_total = df_filtrado["Inversión ($)"].sum()
roi = ((ganancia_total / inversion_total) * 100) if inversion_total > 0 else 0

col1.metric("Ticket Promedio", f"${promedio_venta:,.2f}")
col2.metric("Ganancia Neta Total", f"${ganancia_total:,.2f}")
col3.metric("Pérdidas por Devolución", f"${perdida_total:,.2f}")
col4.metric("ROI (Retorno Inversión)", f"{roi:.1f}%")

st.divider()

# --- GRÁFICOS ---
g1, g2 = st.columns(2)

with g1:
    st.subheader("Ganancia Neta por Categoría")
    fig_cat = px.bar(
        df_filtrado.groupby("Categoría", as_index=False)["Ganancia Neta ($)"].sum(),
        x="Categoría", y="Ganancia Neta ($)", color="Categoría"
    )
    st.plotly_chart(fig_cat, use_container_width=True)

with g2:
    st.subheader("Evolución de Ingresos en el Tiempo")
    df_tiempo = df_filtrado.groupby("Fecha", as_index=False)["Ingresos ($)"].sum().sort_values("Fecha")
    fig_linea = px.line(df_tiempo, x="Fecha", y="Ingresos ($)", markers=True)
    st.plotly_chart(fig_linea, use_container_width=True)

st.subheader("Detalle de Operaciones Filtradas")
st.dataframe(df_filtrado, use_container_width=True)
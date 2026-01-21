import streamlit as st
import sqlite3
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from simulation.schema import migrate
from uuid import uuid4
from simulation.simulator import simulate_cycle
from simulation.analytics import (
    load_producao_diaria,
    monthly_mortality,
    feed_vs_growth,
    mortality_surface_month_population,
    water_quality_mortality_surface
)


DB_NAME = "db/dw_aquicultura_snowflake_style.sqlite"

st.set_page_config(
    page_title="Aquaculture Monte Carlo Simulator",
    layout="wide"
)

st.title("Aquaculture Monte Carlo Simulation Dashboard")
st.write(
    "Interactive simulation and analytical exploration of aquaculture production "
    "with seasonal biology, water quality stress, and Monte Carlo uncertainty."
)
if "UNIDADE_ID" not in st.session_state:
    st.session_state["UNIDADE_ID"] = 1
if "WAS_MIGRATE" not in st.session_state:
    st.session_state["WAS_MIGRATE"] = False

if not st.session_state["WAS_MIGRATE"]:
    migrate()
    st.session_state["WAS_MIGRATE"] = True

st.sidebar.header("Simulation Controls")

dias = st.sidebar.slider(
    "Simulation duration (days)",
    min_value=90,
    max_value=365 * 10,
    value=365 * 5,
    step=30
)

pop_inicial = st.sidebar.number_input(
    "Initial population",
    min_value=100,
    max_value=200_000,
    value=1000,
    step=100
)

peso_inicial = st.sidebar.number_input(
    "Initial average weight (g)",
    min_value=0.5,
    max_value=1000.0,
    value=5.0
)

seed = st.sidebar.number_input(
    "Random seed (reproducibility)",
    min_value=0,
    max_value=999999,
    value=42
)

run_simulation = st.sidebar.button("Run new simulation")

if run_simulation:
    new_run = str(uuid4())
    with st.spinner("Running Monte Carlo simulation..."):
        simulate_cycle(
            unidade_id=st.session_state["UNIDADE_ID"],
            dias=dias,
            populacao_inicial=pop_inicial,
            peso_inicial_g=peso_inicial,
            seed=seed,
            run_id=new_run
        )
    st.sidebar.success("Simulation completed successfully.")

st.sidebar.divider()
st.sidebar.header("Data Filters")

conn = sqlite3.connect(DB_NAME)

runs_df = pd.read_sql(
    "SELECT DISTINCT RUN_ID FROM FACT_PRODUCAO_DIARIA ORDER BY RUN_ID",
    conn
)

units_df = pd.read_sql(
    "SELECT DISTINCT UNIDADE_ID FROM FACT_PRODUCAO_DIARIA ORDER BY UNIDADE_ID",
    conn
)
conn.close()

if runs_df.empty:
    st.warning("No simulation data found. Run a simulation first.")
    st.stop()

selected_run = st.sidebar.selectbox(
    "Simulation run (RUN_ID)",
    runs_df["RUN_ID"]
)

selected_unit = st.sidebar.selectbox(
    "Production unit (UNIDADE_ID)",
    units_df["UNIDADE_ID"]
)
st.session_state["UNIDADE_ID"] = int(units_df["UNIDADE_ID"].max()) + 1

df = load_producao_diaria(
    unidade_id=selected_unit,
    run_id=selected_run
)

if df.empty:
    st.warning("No data available for selected filters.")
    st.stop()

col1, col2, col3, col4 = st.columns(4)
col1.metric("Final Population", int(df["POPULACAO"].iloc[-1]))
col2.metric("Final Biomass (kg)", round(df["BIOMASSA_KG"].iloc[-1], 2))
col3.metric("Total Mortality", int(df["MORTES"].sum()))
col4.metric("Simulation Days", df.shape[0])

st.divider()

col1, col2 = st.columns(2)

with col1:
    fig = px.line(
        df,
        x="DATA",
        y="POPULACAO",
        title="Population Over Time"
    )
    st.plotly_chart(fig, width='stretch')

with col2:
    fig = px.line(
        df,
        x="DATA",
        y="BIOMASSA_KG",
        title="Biomass (kg) Over Time"
    )
    st.plotly_chart(fig, width='stretch')

st.divider()

col3, col4 = st.columns(2)

with col3:
    fig = px.scatter(
        df,
        x="OXIGENIO",
        y="AMONIA",
        color="POPULACAO",
        title="Water Quality Stress (Oxygen vs Ammonia)"
    )
    st.plotly_chart(fig, width='stretch')

with col4:
    df_month = monthly_mortality(df)
    fig = px.bar(
        df_month,
        x="DATA",
        y="MORTES",
        title="Monthly Mortality"
    )
    st.plotly_chart(fig, width='stretch')
st.divider()
fig = px.scatter(
    feed_vs_growth(df),
    x="RACAO_QUALIDADE",
    y="CRESCIMENTO_MEDIO_G",
    trendline="ols",
    title="Feed Quality vs Growth Rate"
)

st.plotly_chart(fig, width='stretch')
st.divider()
st.subheader("3D Mortality Surface: Month × Population")
surface_df = mortality_surface_month_population(df)
pivot = surface_df.pivot(
    index="POP_BIN",
    columns="MES",
    values="MORTES"
).fillna(0)
fig = go.Figure(
    data=[
        go.Surface(
            z=pivot.values,
            x=pivot.columns,
            y=[str(b) for b in pivot.index]
        )
    ]
)
fig.update_layout(
    scene=dict(
        xaxis_title="Month",
        yaxis_title="Population Range",
        zaxis_title="Total Mortality"
    ),
    margin=dict(l=0, r=0, b=0, t=40)
)
st.plotly_chart(fig, width='stretch')
st.divider()
st.subheader("3D Water Quality Stress Surface")

surface_df = water_quality_mortality_surface(df)
pivot = surface_df.pivot(
    index="O2_BIN",
    columns="NH3_BIN",
    values="MORTES"
).fillna(0)
fig = go.Figure(
    data=[
        go.Surface(
            z=pivot.values,
            x=[str(b) for b in pivot.columns],
            y=[str(b) for b in pivot.index]
        )
    ]
)
fig.update_layout(
    scene=dict(
        xaxis_title="Ammonia Range",
        yaxis_title="Dissolved Oxygen Range",
        zaxis_title="Average Daily Mortality"
    ),
    margin=dict(l=0, r=0, b=0, t=40)
)
st.plotly_chart(fig, width='stretch')

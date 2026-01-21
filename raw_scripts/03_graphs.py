import sqlite3
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import os

DB_NAME = "./db/dw_aquicultura_snowflake_style.sqlite"
OUTPUT_DIR = "plots"

os.makedirs(OUTPUT_DIR, exist_ok=True)

# =========================
# LOAD DATA
# =========================
conn = sqlite3.connect(DB_NAME)

df = pd.read_sql("""
SELECT
    DATA,
    POPULACAO,
    BIOMASSA_KG,
    OXIGENIO,
    AMONIA,
    MORTES,
    RACAO_QUALIDADE,
    CRESCIMENTO_MEDIO_G
FROM FACT_PRODUCAO_DIARIA
ORDER BY DATA
""", conn)

conn.close()

df["DATA"] = pd.to_datetime(df["DATA"])

# =========================
# 1) POPULATION OVER TIME
# =========================
fig = px.line(
    df,
    x="DATA",
    y="POPULACAO",
    title="Fish Population Over Time"
)
fig.write_html(f"{OUTPUT_DIR}/population_over_time.html")

# =========================
# 2) BIOMASS OVER TIME
# =========================
fig = px.line(
    df,
    x="DATA",
    y="BIOMASSA_KG",
    title="Total Biomass (kg) Over Time"
)
fig.write_html(f"{OUTPUT_DIR}/biomass_over_time.html")

# =========================
# 3) OXYGEN vs AMMONIA
# =========================
fig = px.scatter(
    df,
    x="OXIGENIO",
    y="AMONIA",
    color="POPULACAO",
    title="Water Quality Stress: Oxygen vs Ammonia",
    labels={
        "OXIGENIO": "Dissolved Oxygen",
        "AMONIA": "Ammonia"
    }
)
fig.write_html(f"{OUTPUT_DIR}/oxygen_vs_ammonia.html")

# =========================
# 4) DAILY MORTALITY
# =========================
df_monthly_mortality = (
    df
    .set_index("DATA")
    .resample("ME")["MORTES"]
    .sum()
    .reset_index()
)
fig = px.bar(
    df_monthly_mortality,
    x="DATA",
    y="MORTES",
    title="Monthly Mortality"
)
fig.write_html(f"{OUTPUT_DIR}/monthly_mortality.html")

#===========================
# 5) FEED QUALITY vs GROWTH
#=========================
fig = px.scatter(
    df,
    x="RACAO_QUALIDADE",
    y="CRESCIMENTO_MEDIO_G",
    trendline="ols",
    title="Feed Quality vs Growth Rate"
)
fig.write_html(f"{OUTPUT_DIR}/feed_quality_vs_growth.html")

print("All Plotly graphs generated and saved as HTML.")


df["MES"] = df["DATA"].dt.to_period("M").astype(str)

# Bin population to create a grid
df["POP_BIN"] = pd.cut(df["POPULACAO"], bins=20)

pivot_mortality = (
    df
    .groupby(["MES", "POP_BIN"], observed=False)["MORTES"]
    .sum()
    .reset_index()
)

pivot_table = pivot_mortality.pivot(
    index="POP_BIN",
    columns="MES",
    values="MORTES"
).fillna(0)

fig = go.Figure(
    data=[
        go.Surface(
            z=pivot_table.values,
            x=pivot_table.columns,
            y=[str(b) for b in pivot_table.index]
        )
    ]
)

fig.update_layout(
    title="Mortality Surface: Month x Population",
    scene=dict(
        xaxis_title="Month",
        yaxis_title="Population Range",
        zaxis_title="Total Mortality"
    )
)

fig.write_html(f"{OUTPUT_DIR}/mortality_surface_month_population.html")


# =========================
# SURFACE 2: Oxygen x Ammonia x Mortality
# =========================

df["O2_BIN"] = pd.cut(df["OXIGENIO"], bins=20)
df["NH3_BIN"] = pd.cut(df["AMONIA"], bins=20)

pivot_water = (
    df
    .groupby(["O2_BIN", "NH3_BIN"], observed=False)["MORTES"]
    .mean()
    .reset_index()
)

pivot_table = pivot_water.pivot(
    index="O2_BIN",
    columns="NH3_BIN",
    values="MORTES"
).fillna(0)

fig = go.Figure(
    data=[
        go.Surface(
            z=pivot_table.values,
            x=[str(b) for b in pivot_table.columns],
            y=[str(b) for b in pivot_table.index]
        )
    ]
)

fig.update_layout(
    title="Water Quality Stress Surface",
    scene=dict(
        xaxis_title="Ammonia Range",
        yaxis_title="Dissolved Oxygen Range",
        zaxis_title="Average Daily Mortality"
    )
)

fig.write_html(f"{OUTPUT_DIR}/water_quality_mortality_surface.html")

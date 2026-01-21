import sqlite3
import pandas as pd

DB_NAME = "db/dw_aquicultura_snowflake_style.sqlite"


# =========================
# BASE LOADER (FILTERABLE)
# =========================

def load_producao_diaria(
    unidade_id: int | None = None,
    run_id: str | None = None
) -> pd.DataFrame:
    where = []
    params = []

    if unidade_id is not None:
        where.append("UNIDADE_ID = ?")
        params.append(unidade_id)

    if run_id is not None:
        where.append("RUN_ID = ?")
        params.append(run_id)

    where_sql = "WHERE " + " AND ".join(where) if where else ""

    conn = sqlite3.connect(DB_NAME)

    df = pd.read_sql(
        f"""
        SELECT
            RUN_ID,
            DATA,
            UNIDADE_ID,
            POPULACAO,
            BIOMASSA_KG,
            OXIGENIO,
            AMONIA,
            MORTES,
            RACAO_QUALIDADE,
            CRESCIMENTO_MEDIO_G
        FROM FACT_PRODUCAO_DIARIA
        {where_sql}
        ORDER BY DATA
        """,
        conn,
        params=params
    )

    conn.close()
    df["DATA"] = pd.to_datetime(df["DATA"])
    return df


def load_colheita() -> pd.DataFrame:
    conn = sqlite3.connect(DB_NAME)

    df = pd.read_sql("""
        SELECT
            *
        FROM FACT_COLHEITA
        ORDER BY DATA_FIM DESC
    """, conn)

    conn.close()
    return df


# =========================
# TIME SERIES AGGREGATIONS
# =========================

def population_timeseries(df: pd.DataFrame) -> pd.DataFrame:
    return df[["DATA", "POPULACAO"]]


def biomass_timeseries(df: pd.DataFrame) -> pd.DataFrame:
    return df[["DATA", "BIOMASSA_KG"]]


def monthly_mortality(df: pd.DataFrame) -> pd.DataFrame:
    return (
        df
        .set_index("DATA")
        .resample("ME")["MORTES"]
        .sum()
        .reset_index()
    )


# =========================
# STRESS & PERFORMANCE
# =========================

def water_quality_stress(df: pd.DataFrame) -> pd.DataFrame:
    return df[["OXIGENIO", "AMONIA", "POPULACAO", "MORTES"]]


def feed_vs_growth(df: pd.DataFrame) -> pd.DataFrame:
    return df[["RACAO_QUALIDADE", "CRESCIMENTO_MEDIO_G"]]


# =========================
# ADVANCED AGGREGATIONS
# =========================

def mortality_by_population_band(
    df: pd.DataFrame,
    bins: int = 20
) -> pd.DataFrame:
    tmp = df.copy()
    tmp["POP_BIN"] = pd.cut(tmp["POPULACAO"], bins=bins)

    return (
        tmp
        .groupby("POP_BIN", observed=False)["MORTES"]
        .sum()
        .reset_index()
    )


def mortality_surface_month_population(
    df: pd.DataFrame,
    bins: int = 20
) -> pd.DataFrame:
    tmp = df.copy()
    tmp["MES"] = tmp["DATA"].dt.to_period("M").astype(str)
    tmp["POP_BIN"] = pd.cut(tmp["POPULACAO"], bins=bins)

    return (
        tmp
        .groupby(["MES", "POP_BIN"], observed=False)["MORTES"]
        .sum()
        .reset_index()
    )


def water_quality_mortality_surface(
    df: pd.DataFrame,
    bins: int = 20
) -> pd.DataFrame:
    tmp = df.copy()
    tmp["O2_BIN"] = pd.cut(tmp["OXIGENIO"], bins=bins)
    tmp["NH3_BIN"] = pd.cut(tmp["AMONIA"], bins=bins)

    return (
        tmp
        .groupby(["O2_BIN", "NH3_BIN"], observed=False)["MORTES"]
        .mean()
        .reset_index()
    )
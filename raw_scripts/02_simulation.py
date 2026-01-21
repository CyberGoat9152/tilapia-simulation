import sqlite3
import random
from collections import deque
from datetime import date, timedelta

DB_NAME = "./db/dw_aquicultura_snowflake_style.sqlite"

# =========================
# DATABASE CONNECTION
# =========================
conn = sqlite3.connect(DB_NAME)
cursor = conn.cursor()

# =================
# FACT TABLES
# =================
cursor.execute("""
CREATE TABLE IF NOT EXISTS FACT_PRODUCAO_DIARIA (
    PRODUCAO_ID INTEGER PRIMARY KEY AUTOINCREMENT,
    RUN_ID TEXT,
    DATA TEXT,
    UNIDADE_ID INTEGER,
    POPULACAO INTEGER,
    BIOMASSA_KG REAL,
    CRESCIMENTO_MEDIO_G REAL,
    RACAO_QUALIDADE REAL,
    RACAO_KG REAL,
    OXIGENIO REAL,
    AMONIA REAL,
    MORTES INTEGER
);
""")

cursor.execute("""
CREATE TABLE IF NOT EXISTS FACT_COLHEITA (
    COLHEITA_ID INTEGER PRIMARY KEY AUTOINCREMENT,
    UNIDADE_ID INTEGER,
    DATA_INICIO TEXT,
    DATA_FIM TEXT,
    POPULACAO_INICIAL INTEGER,
    POPULACAO_FINAL INTEGER,
    BIOMASSA_FINAL_KG REAL,
    TAXA_SOBREVIVENCIA REAL,
    DIAS_CICLO INTEGER
);
""")

conn.commit()

# ==========================
# MONTE CARLO SIMULATOR
# ==========================
def simulate_cycle(
    unidade_id=1,
    dias=365 * 5,
    populacao_inicial=1000,
    peso_inicial_g=5
):
    data_atual = date.today()
    populacao = populacao_inicial
    peso_medio = peso_inicial_g
    pop_inicial = populacao

    # ---------------------
    # DISASTER STATE
    # ---------------------
    disaster_active = False
    disaster_days_left = 0
    disaster_severity = 0.0

    # ---------------------
    # SALES & RESTOCKING
    # ---------------------
    dias_mes = 30

    sale_window_days = 6 * dias_mes
    sale_target_pct = random.uniform(0.30, 0.70)
    sale_target_total = int(populacao_inicial * sale_target_pct)
    sale_remaining = sale_target_total

    restock_delay_days = 7 * dias_mes
    sales_history = deque()  # (dia, quantidade_vendida)

    for dia in range(dias):

        # ---------------------
        # DISASTER START
        # ---------------------
        if not disaster_active and random.random() < 0.0007:
            disaster_active = True
            disaster_days_left = random.randint(2, 5)
            disaster_severity = random.uniform(1.5, 3.0)

        # ---------------------
        # FEED & GROWTH
        # ---------------------
        racao_qualidade = random.uniform(0.5, 1.5)
        racao_kg = populacao * peso_medio / 1000 * random.uniform(0.02, 0.04)

        crescimento = max(0, random.gauss(1.2, 0.3) * racao_qualidade)
        peso_medio += crescimento

        # ---------------------
        # SEASONAL BIRTH RATE (BRAZIL)
        # Spring: Sep–Nov (9–11)
        # Summer: Dec–Feb (12–2)
        # ---------------------
        mes = data_atual.month
        is_spring_summer = mes in (9, 10, 11, 12, 1, 2)

        birth_multiplier = 2.0 if is_spring_summer else 1.0

        if racao_qualidade > 1.2:
            taxa_natalidade = random.uniform(0.001, 0.005) * birth_multiplier
            novos_peixes = int(populacao * taxa_natalidade)
            populacao += novos_peixes

        # ---------------------
        # WATER QUALITY
        # ---------------------
        oxigenio = random.gauss(6.0, 0.5) - (racao_qualidade * 0.8)
        amonia = (
            random.gauss(0.3, 0.1)
            + (populacao / 10000)
            + (racao_qualidade * 0.2)
        )

        # ---------------------
        # DISASTER EFFECT
        # ---------------------
        if disaster_active:
            oxigenio -= random.uniform(2.5, 4.5) * disaster_severity
            amonia += random.uniform(1.5, 3.5) * disaster_severity

            disaster_days_left -= 1
            if disaster_days_left <= 0:
                disaster_active = False
                disaster_severity = 0.0

        # ---------------------
        # MORTALITY MODEL
        # ---------------------
        mortalidade_base = 0.001

        if oxigenio < 4:
            mortalidade_base += (4 - oxigenio) * 0.02

        if amonia > 1:
            mortalidade_base += (amonia - 1) * 0.03

        if disaster_active:
            mortalidade_base *= random.uniform(3, 6)

        mortes = int(populacao * mortalidade_base * random.uniform(0.5, 1.5))
        mortes = min(mortes, populacao)
        populacao -= mortes

        # ---------------------
        # MONTHLY SALES (6 MONTHS)
        # ---------------------
        if dia < sale_window_days and dia % dias_mes == 0 and sale_remaining > 0:
            meses_restantes = max(1, (sale_window_days - dia) // dias_mes)
            venda_mes = min(int(sale_remaining / meses_restantes), populacao)

            populacao -= venda_mes
            sale_remaining -= venda_mes
            sales_history.append((dia, venda_mes))

        # ---------------------
        # RESTOCKING (7 MONTH DELAY)
        # ---------------------
        while sales_history and dia - sales_history[0][0] >= restock_delay_days:
            _, vendidos = sales_history.popleft()
            populacao += vendidos // 10

        # ---------------------
        # METRICS & INSERT
        # ---------------------
        biomassa_kg = populacao * peso_medio / 1000

        cursor.execute("""
        INSERT INTO FACT_PRODUCAO_DIARIA (
            RUN_ID, DATA, UNIDADE_ID, POPULACAO, BIOMASSA_KG,
            CRESCIMENTO_MEDIO_G, RACAO_QUALIDADE, RACAO_KG,
            OXIGENIO, AMONIA, MORTES
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            "78cd346e-9e08-4d36-9832-e49ec51d23b8",
            data_atual.isoformat(),
            unidade_id,
            populacao,
            biomassa_kg,
            crescimento,
            racao_qualidade,
            racao_kg,
            oxigenio,
            amonia,
            mortes
        ))

        data_atual += timedelta(days=1)

    # ---------------------
    # FINAL SUMMARY
    # ---------------------
    taxa_sobrevivencia = populacao / pop_inicial

    cursor.execute("""
    INSERT INTO FACT_COLHEITA (
        UNIDADE_ID, DATA_INICIO, DATA_FIM,
        POPULACAO_INICIAL, POPULACAO_FINAL,
        BIOMASSA_FINAL_KG, TAXA_SOBREVIVENCIA, DIAS_CICLO
    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        unidade_id,
        date.today().isoformat(),
        data_atual.isoformat(),
        pop_inicial,
        populacao,
        biomassa_kg,
        taxa_sobrevivencia,
        dias
    ))

    conn.commit()

# ====================
# RUN SIMULATION
# ====================
simulate_cycle()
conn.close()

print("Monte Carlo aquaculture simulation completed successfully.")

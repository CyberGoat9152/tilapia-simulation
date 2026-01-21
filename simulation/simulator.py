# simulation/simulator.py
import sqlite3
import random
from collections import deque
from datetime import date, timedelta
import uuid

DB_NAME = "db/dw_aquicultura_snowflake_style.sqlite"

def simulate_cycle(
    unidade_id: int,
    dias: int,
    populacao_inicial: int,
    peso_inicial_g: float,
    seed: int | None = None,
    run_id: str = str(uuid.uuid4())
):
    if seed is not None:
        random.seed(seed)

    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()

    data_atual = date.today()
    populacao = populacao_inicial
    peso_medio = peso_inicial_g
    pop_inicial = populacao

    disaster_active = False
    disaster_days_left = 0
    disaster_severity = 0.0

    dias_mes = 30
    sale_window_days = 6 * dias_mes
    sale_target_pct = random.uniform(0.30, 0.70)
    sale_target_total = int(populacao_inicial * sale_target_pct)
    sale_remaining = sale_target_total

    restock_delay_days = 7 * dias_mes
    sales_history = deque()

    for dia in range(dias):
        if not disaster_active and random.random() < 0.0007:
            disaster_active = True
            disaster_days_left = random.randint(2, 5)
            disaster_severity = random.uniform(1.5, 3.0)

        racao_qualidade = random.uniform(0.5, 1.5)
        racao_kg = populacao * peso_medio / 1000 * random.uniform(0.02, 0.04)

        crescimento = max(0, random.gauss(1.2, 0.3) * racao_qualidade)
        peso_medio += crescimento

        mes = data_atual.month
        is_spring_summer = mes in (9, 10, 11, 12, 1, 2)
        birth_multiplier = 2.0 if is_spring_summer else 1.0

        if racao_qualidade > 1.2:
            taxa_natalidade = random.uniform(0.001, 0.005) * birth_multiplier
            populacao += int(populacao * taxa_natalidade)

        oxigenio = random.gauss(6.0, 0.5) - (racao_qualidade * 0.8)
        amonia = random.gauss(0.3, 0.1) + (populacao / 10000) + (racao_qualidade * 0.2)

        if disaster_active:
            oxigenio -= random.uniform(2.5, 4.5) * disaster_severity
            amonia += random.uniform(1.5, 3.5) * disaster_severity
            disaster_days_left -= 1
            if disaster_days_left <= 0:
                disaster_active = False

        mortalidade = 0.001
        if oxigenio < 4:
            mortalidade += (4 - oxigenio) * 0.02
        if amonia > 1:
            mortalidade += (amonia - 1) * 0.03
        if disaster_active:
            mortalidade *= random.uniform(3, 6)

        mortes = min(int(populacao * mortalidade), populacao)
        populacao -= mortes

        biomassa_kg = populacao * peso_medio / 1000

        cursor.execute("""
        INSERT INTO FACT_PRODUCAO_DIARIA
        (RUN_ID, DATA, UNIDADE_ID, POPULACAO, BIOMASSA_KG,
         CRESCIMENTO_MEDIO_G, RACAO_QUALIDADE, RACAO_KG,
         OXIGENIO, AMONIA, MORTES)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            run_id,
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

    conn.commit()
    conn.close()

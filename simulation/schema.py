import sqlite3
def migrate():
    DB_NAME = "db/dw_aquicultura_snowflake_style.sqlite"

    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()

    #===============#
    #   DIM_TEMPO   #
    #===============#
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS DIM_TEMPO (
        TEMPO_ID INTEGER PRIMARY KEY AUTOINCREMENT,
        DATA TEXT NOT NULL,
        DIA INTEGER,
        MES INTEGER,
        ANO INTEGER,
        TRIMESTRE INTEGER,
        NOME_MES TEXT,
        DIA_SEMANA TEXT
    );
    """)

    #===========================#
    #   DIM_ESTRUTURA_CULTIVO   #
    #===========================#
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS DIM_ESTRUTURA_CULTIVO (
        ESTRUTURA_ID INTEGER PRIMARY KEY AUTOINCREMENT,
        TIPO TEXT NOT NULL,
        MATERIAL TEXT,
        DESCRICAO TEXT
    );
    """)

    #==========================#
    #   DIM_SISTEMA_PRODUCAO   #
    #==========================#
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS DIM_SISTEMA_PRODUCAO (
        SISTEMA_ID INTEGER PRIMARY KEY AUTOINCREMENT,
        NOME TEXT NOT NULL,
        DENSIDADE_MEDIA REAL,
        NIVEL_TECNOLOGIA TEXT
    );
    """)

    #=======================#
    #   DIM_FASE_PRODUCAO   #
    #=======================#
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS DIM_FASE_PRODUCAO (
        FASE_ID INTEGER PRIMARY KEY AUTOINCREMENT,
        NOME TEXT NOT NULL,
        PESO_INICIAL_G REAL,
        PESO_FINAL_G REAL
    );
    """)

    #===============#
    #   DIM_RACAO   #
    #===============#
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS DIM_RACAO (
        RACAO_ID INTEGER PRIMARY KEY AUTOINCREMENT,
        NOME TEXT,
        TIPO TEXT,
        TEOR_PROTEINA_PCT REAL,
        GRANULOMETRIA_MM REAL,
        FASE_RECOMENDADA TEXT
    );
    """)

    #=========================#
    #   DIM_PARAMETROS_AGUA   #
    #=========================#
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS DIM_PARAMETROS_AGUA (
        PARAMETROS_ID INTEGER PRIMARY KEY AUTOINCREMENT,
        TEMPERATURA_MIN REAL,
        TEMPERATURA_MAX REAL,
        OXIGENIO_DISSOLVIDO_MIN REAL,
        AMONIA_MAX REAL,
        NITRITO_MAX REAL,
        ALCALINIDADE_MIN REAL,
        DUREZA_MIN REAL,
        TRANSPARENCIA_MIN REAL
    );
    """)

    #==========================#
    #   DIM_UNIDADE_PRODUCAO   #
    #==========================#
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS DIM_UNIDADE_PRODUCAO (
        UNIDADE_ID INTEGER PRIMARY KEY AUTOINCREMENT,
        NOME TEXT,
        AREA_M2 REAL,
        VOLUME_M3 REAL,
        ESTRUTURA_ID INTEGER,
        SISTEMA_ID INTEGER
        -- NO FOREIGN KEYS ON PURPOSE (Snowflake-style)
    );
    """)

    #==============================#
    #   DIM_TAMANHO_PESO_TILAPIA   #
    #==============================#
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS DIM_TAMANHO_PESO_TILAPIA (
        TAMANHO_PESO_ID INTEGER PRIMARY KEY AUTOINCREMENT,
        CLASSE_TAMANHO INTEGER NOT NULL,       -- in centimeters
        PESO_MIN_G REAL,
        PESO_MAX_G REAL,
        COMPRIMENTO_MIN_CM REAL,
        COMPRIMENTO_MAX_CM REAL,
        FASE_ASSOCIADA TEXT                 -- alevino, juvenil, engorda
    );
    """)

    #=============================#
    #   DIM_MORTALIDADE_TILAPIA   #
    #=============================#
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS DIM_MORTALIDADE_TILAPIA (
        MORTALIDADE_ID INTEGER PRIMARY KEY AUTOINCREMENT,
        TIPO_MORTALIDADE TEXT NOT NULL,      -- doenca, manejo, predacao, qualidade_agua
        CAUSA_PRINCIPAL TEXT,                -- amonia, baixo_oxigenio, bacteriana, estresse
        SEVERIDADE TEXT,                     -- baixa, media, alta
        EVITAVEL TEXT                        -- sim, nao
    );
    """)
    conn.commit()
    #==========================#
    #   FACT_PRODUCAO_DIARIA   #
    #==========================#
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

    #===================#
    #   FACT_COLHEITA   #
    #===================#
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
    conn.close()

    print("SQLite dimension tables created using Snowflake-style modeling.")

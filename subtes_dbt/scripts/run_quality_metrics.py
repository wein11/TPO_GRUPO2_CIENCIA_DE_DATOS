"""Calcula las métricas de calidad sobre data/subte_consolidado.parquet."""

import os
from pathlib import Path

import duckdb

PROJECT_ROOT = Path(__file__).resolve().parent.parent
PARQUET = PROJECT_ROOT / "data" / "subte_consolidado.parquet"
TEMP_DIR = PROJECT_ROOT / "data" / "duckdb_tmp"

QUERY = f"""
WITH fuente AS (
    SELECT * FROM read_parquet('{PARQUET.as_posix()}')
),
flags AS (
    SELECT
        CASE WHEN cantidad_pasajeros IS NOT NULL AND TRY_CAST(cantidad_pasajeros AS DOUBLE) >= 0 THEN 1 ELSE 0 END AS pasajero_valido,
        CASE WHEN linea IN ('Línea A', 'Línea B', 'Línea C', 'Línea D', 'Línea E', 'Línea H') THEN 1 ELSE 0 END AS linea_valida,
        CASE WHEN fecha IS NOT NULL AND linea IS NOT NULL AND estacion IS NOT NULL AND cantidad_pasajeros IS NOT NULL THEN 1 ELSE 0 END AS fila_completa
    FROM fuente
),
base AS (
    SELECT
        COUNT(*) AS total_filas,
        SUM(fila_completa) AS filas_completas,
        ROUND(100.0 * SUM(fila_completa) / NULLIF(COUNT(*), 0), 2) AS pct_completitud,
        SUM(pasajero_valido) AS filas_pax_validos,
        ROUND(100.0 * SUM(pasajero_valido) / NULLIF(COUNT(*), 0), 2) AS pct_pax_validos,
        SUM(linea_valida) AS filas_linea_valida,
        ROUND(100.0 * SUM(linea_valida) / NULLIF(COUNT(*), 0), 2) AS pct_linea_valida
    FROM flags
),
claves AS (
    SELECT COUNT(*) AS apariciones
    FROM fuente
    GROUP BY fecha, hora, linea, estacion, molinete
),
unicidad AS (
    SELECT
        SUM(CASE WHEN apariciones = 1 THEN 1 ELSE 0 END) AS filas_clave_unica,
        SUM(apariciones) AS total_chk
    FROM claves
)
SELECT
    base.total_filas, base.filas_completas, base.pct_completitud,
    base.filas_pax_validos, base.pct_pax_validos,
    base.filas_linea_valida, base.pct_linea_valida,
    unicidad.filas_clave_unica,
    ROUND(100.0 * unicidad.filas_clave_unica / NULLIF(unicidad.total_chk, 0), 4) AS pct_unicidad
FROM base CROSS JOIN unicidad
"""

TEMP_DIR.mkdir(parents=True, exist_ok=True)
os.chdir(PROJECT_ROOT)
con = duckdb.connect()
con.execute(f"SET temp_directory='{TEMP_DIR.as_posix()}'")
con.execute("SET preserve_insertion_order=false")
row = con.sql(QUERY).fetchone()
con.close()

cols = [
    "total_filas", "filas_completas", "pct_completitud",
    "filas_pax_validos", "pct_pax_validos",
    "filas_linea_valida", "pct_linea_valida",
    "filas_clave_unica", "pct_unicidad",
]
res = dict(zip(cols, row))

umbrales = {
    "Completitud": (res["pct_completitud"], 98.0),
    "Validez pasajeros": (res["pct_pax_validos"], 99.9),
    "Unicidad": (res["pct_unicidad"], 99.9),
    "Validez línea": (res["pct_linea_valida"], 99.5),
}

print(f"Total de filas: {res['total_filas']:,}\n")
print(f"{'Métrica':<20} {'Valor':>10} {'Umbral':>8} {'Estado':>8}")
print("-" * 48)
for nombre, (valor, umbral) in umbrales.items():
    estado = "PASA" if valor >= umbral else "FALLA"
    print(f"{nombre:<20} {valor:>9}% {umbral:>7}% {estado:>8}")

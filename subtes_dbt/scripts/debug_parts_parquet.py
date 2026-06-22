import os
from pathlib import Path

import duckdb

os.chdir(r"c:\Users\CristianAgustínMolin\Documents\Facultad\Ciencia de datos\TPO\proyecto_subte")
out_dir = Path("data/raw_parts")
out_dir.mkdir(parents=True, exist_ok=True)

parts = [
    ("2015", "SELECT CAST(fecha AS DATE) AS fecha, linea, estacion, molinete, total AS cantidad_pasajeros FROM read_csv_auto('seeds/molinetes-2015.csv')"),
    ("2016", "SELECT CAST(FECHA AS DATE), LINEA, ESTACION, MOLINETE, TOTAL FROM read_csv_auto('seeds/molinetes_2016.csv')"),
    ("2017", "SELECT CAST(FECHA AS DATE), LINEA, ESTACION, MOLINETE, TOTAL FROM read_csv_auto('seeds/molinetes_2017.csv')"),
    ("2018_2019", "SELECT CAST(fecha AS DATE), linea, estacion, molinete, total FROM read_csv_auto(['seeds/molinetes-subte-18.csv', 'seeds/datahistorica122019.csv'])"),
    ("2020", "SELECT COALESCE(TRY_STRPTIME(FECHA, '%Y-%m-%d')::DATE, TRY_STRPTIME(FECHA, '%d/%m/%Y')::DATE, TRY_STRPTIME(FECHA, '%m/%d/%Y')::DATE), LINEA, ESTACION, MOLINETE, pax_TOTAL FROM read_csv_auto('seeds/historico2.csv', all_varchar=true)"),
    ("2021", "SELECT TRY_CAST(FECHA AS DATE), LINEA, ESTACION, MOLINETE, pax_TOTAL FROM read_csv_auto('seeds/historico_2021.csv', delim=';', all_varchar=true)"),
    ("2022_2024", "SELECT TRY_CAST(FECHA AS DATE), LINEA, ESTACION, MOLINETE, pax_TOTAL FROM read_csv_auto(['seeds/molinetes-2022/*.csv', 'seeds/molinetes-2023/*.csv', 'seeds/molinetes-2024/*.csv'], delim=';', union_by_name=true, ignore_errors=true)"),
]

for name, query in parts:
    target = out_dir / f"{name}.parquet"
    duckdb.sql(query).write_parquet(str(target))
    print(name, target.stat().st_size)

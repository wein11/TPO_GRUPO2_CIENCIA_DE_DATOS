{{ config(materialized='view') }}

-- Dataset consolidado persistido en Parquet (capa RAW/Bronze).
-- Generar con: python scripts/build_subte_consolidado_parquet.py
SELECT
    fecha,
    hora,
    linea,
    estacion,
    molinete,
    cantidad_pasajeros
FROM read_parquet('data/subte_consolidado.parquet')

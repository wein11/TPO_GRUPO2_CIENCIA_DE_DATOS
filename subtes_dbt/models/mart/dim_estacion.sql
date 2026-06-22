{{ config(materialized='external', location='data/mart/dim_estacion.parquet') }}

-- Dimensión estación: combinación única de línea + estación.
-- La clave surrogate es linea_id || '|' || estacion para garantizar
-- unicidad (misma estación puede existir en varias líneas, ej: "Constitución").

SELECT DISTINCT
    linea || '|' || estacion    AS estacion_id,
    estacion                    AS estacion_nombre,
    linea                       AS linea_id,
    CASE linea
        WHEN 'Línea A' THEN 'A'
        WHEN 'Línea B' THEN 'B'
        WHEN 'Línea C' THEN 'C'
        WHEN 'Línea D' THEN 'D'
        WHEN 'Línea E' THEN 'E'
        WHEN 'Línea H' THEN 'H'
    END                         AS codigo_linea
FROM {{ ref('stg_subte') }}
ORDER BY linea_id, estacion_nombre

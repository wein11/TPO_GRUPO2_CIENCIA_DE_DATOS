{{ config(materialized='external', location='data/mart/dim_linea.parquet') }}

-- Dimensión línea: catálogo de las 6 líneas oficiales del Subte BA.

SELECT DISTINCT
    linea                       AS linea_id,
    linea                       AS linea_nombre,
    CASE linea
        WHEN 'Línea A' THEN 'A'
        WHEN 'Línea B' THEN 'B'
        WHEN 'Línea C' THEN 'C'
        WHEN 'Línea D' THEN 'D'
        WHEN 'Línea E' THEN 'E'
        WHEN 'Línea H' THEN 'H'
    END                         AS codigo_linea,
    CASE linea
        WHEN 'Línea A' THEN 'Plaza de Mayo - San Pedrito'
        WHEN 'Línea B' THEN 'Leandro N. Alem - Juan Manuel de Rosas'
        WHEN 'Línea C' THEN 'Constitución - Retiro'
        WHEN 'Línea D' THEN 'Catedral - Congreso de Tucumán'
        WHEN 'Línea E' THEN 'Bolívar - Villa Lugano'
        WHEN 'Línea H' THEN 'Hospitales - Facultad de Derecho'
    END                         AS recorrido
FROM {{ ref('stg_subte') }}
ORDER BY codigo_linea

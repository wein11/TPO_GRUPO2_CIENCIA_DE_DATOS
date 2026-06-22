-- Unicidad por debajo del umbral (99.9%).
-- Severidad 'warn': sabemos que RAW tiene duplicados (concentrados en 2020) y
-- que se corrigen en la capa STG. Lo dejamos como advertencia para que `dbt build`
-- termine OK, pero el hallazgo sigue visible en la salida.
{{ config(severity='warn') }}

SELECT porcentaje_unicidad
FROM {{ ref('data_quality_metrics') }}
WHERE porcentaje_unicidad < 99.9

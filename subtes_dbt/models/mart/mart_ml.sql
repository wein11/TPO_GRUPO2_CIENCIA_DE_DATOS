{{ config(materialized='external', location='data/mart_ml/mart_ml.parquet') }}

-- MART_ML: dataset preparado para el modelo de Machine Learning.
-- 
-- Objetivo sugerido: predecir la demanda diaria de pasajeros por estación.
-- (Regresión — target: total_pasajeros_dia)
--
-- Features incluidas:
--   - anio, mes, dia_semana_num: capturan estacionalidad y tendencia
--   - es_fin_de_semana: diferencia patrones hábil/finde
--   - linea, estacion: identidad del punto de medición
--   - promedio_historico_estacion: baseline de demanda esperada
--   - promedio_mes_estacion: baseline mensual por estación
--
-- Una fila = un día × una estación × una línea.
-- El alumno de ML puede usar esta tabla directamente con sklearn.

WITH base AS (
    SELECT
        fecha,
        anio,
        mes,
        dia_semana     AS dia_semana_num,
        es_fin_de_semana,
        linea,
        estacion,
        SUM(cantidad_pasajeros) AS total_pasajeros_dia
    FROM {{ ref('stg_subte') }}
    GROUP BY fecha, anio, mes, dia_semana, es_fin_de_semana, linea, estacion
),

-- Baseline histórico por estación (promedio de toda la serie)
promedio_historico AS (
    SELECT
        linea,
        estacion,
        AVG(total_pasajeros_dia) AS promedio_historico_estacion
    FROM base
    GROUP BY linea, estacion
),

-- Baseline mensual por estación (captura estacionalidad)
promedio_mensual AS (
    SELECT
        linea,
        estacion,
        mes,
        AVG(total_pasajeros_dia) AS promedio_mes_estacion
    FROM base
    GROUP BY linea, estacion, mes
)

SELECT
    b.fecha,
    b.anio,
    b.mes,
    b.dia_semana_num,
    b.es_fin_de_semana,
    b.linea,
    b.estacion,
    ROUND(h.promedio_historico_estacion, 2)  AS promedio_historico_estacion,
    ROUND(m.promedio_mes_estacion, 2)         AS promedio_mes_estacion,
    b.total_pasajeros_dia                     AS total_pasajeros_dia  -- TARGET
FROM base b
INNER JOIN promedio_historico h
    ON h.linea = b.linea AND h.estacion = b.estacion
INNER JOIN promedio_mensual m
    ON m.linea = b.linea AND m.estacion = b.estacion AND m.mes = b.mes
ORDER BY b.fecha, b.linea, b.estacion

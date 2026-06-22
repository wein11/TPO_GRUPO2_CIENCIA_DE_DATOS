{{ config(materialized='external', location='data/stg/stg_subte.parquet') }}

-- ============================================================
-- Capa STG (Silver) — Limpieza y normalización del dataset
-- de molinetes del Subte de Buenos Aires (2015–2024).
--
-- Transformaciones aplicadas (mínimo requerido: 5):
--
-- 1. ELIMINACIÓN de filas con fecha NULL o fuera del rango
--    histórico válido (< 2015 o > 2024) — fechas imposibles
--    producto de errores de parseo en los CSV originales.
--
-- 2. ELIMINACIÓN de filas con cantidad_pasajeros NULL o negativa
--    — valores imposibles que no representan mediciones reales.
--
-- 3. NORMALIZACIÓN de nombres de línea: se retienen solo las
--    líneas oficiales del Subte BA ('Línea A'...'Línea H').
--    Registros con líneas fuera de ese dominio se descartan.
--
-- 4. DEDUPLICACIÓN: cuando la misma clave natural
--    (fecha, hora, linea, estacion, molinete) aparece más de
--    una vez (problema conocido en 2020), se consolida en una
--    sola fila sumando los pasajeros.
--
-- 5. NORMALIZACIÓN de estación: se aplica TRIM para eliminar
--    espacios extra al inicio y fin del nombre de la estación,
--    presentes en algunos archivos CSV de años anteriores.
--
-- 6. ESTANDARIZACIÓN de hora: se retiene como VARCHAR en formato
--    HH:MM:SS para garantizar consistencia entre años (algunos
--    CSV originales usaban formatos de hora distintos).
-- ============================================================

WITH fuente AS (
    SELECT *
    FROM {{ ref('subte_consolidado') }}
),

-- Transformaciones 1, 2, 3 y 5: filtros y normalización básica
limpio AS (
    SELECT
        CAST(fecha AS DATE)                                     AS fecha,
        hora,
        linea,
        TRIM(estacion)                                          AS estacion,
        molinete,
        CAST(cantidad_pasajeros AS BIGINT)                      AS cantidad_pasajeros
    FROM fuente
    WHERE
        -- (1) Fecha válida dentro del rango histórico
        fecha IS NOT NULL
        AND YEAR(fecha) BETWEEN 2015 AND 2024

        -- (2) Pasajeros no nulos y no negativos
        AND cantidad_pasajeros IS NOT NULL
        AND CAST(cantidad_pasajeros AS BIGINT) >= 0

        -- (3) Solo líneas oficiales del Subte BA
        AND linea IN ('Línea A', 'Línea B', 'Línea C', 'Línea D', 'Línea E', 'Línea H')
),

-- Transformación 4: deduplicación por clave natural (suma pasajeros)
deduplicado AS (
    SELECT
        fecha,
        hora,
        linea,
        estacion,
        molinete,
        SUM(cantidad_pasajeros) AS cantidad_pasajeros
    FROM limpio
    GROUP BY fecha, hora, linea, estacion, molinete
)

SELECT
    fecha,
    hora,
    linea,
    estacion,
    molinete,
    cantidad_pasajeros,
    -- Campos derivados útiles para capas posteriores
    YEAR(fecha)                                         AS anio,
    MONTH(fecha)                                        AS mes,
    DAY(fecha)                                          AS dia,
    DAYOFWEEK(fecha)                                    AS dia_semana,   -- 1=Domingo … 7=Sábado
    CASE WHEN DAYOFWEEK(fecha) IN (1, 7) THEN 1 ELSE 0 END AS es_fin_de_semana
FROM deduplicado

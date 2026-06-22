{{ config(materialized='table') }}

-- Métricas de calidad de datos para el conjunto subte_consolidado.
-- Estas métricas se definieron en base a hipótesis de análisis y a las características
-- esperadas de los datos históricos de molinetes del subte.
--
-- Hipótesis:
-- 1) Las filas deben tener completitud en las columnas clave: fecha, linea, estacion y cantidad_pasajeros.
-- 2) Los conteos de pasajeros no deben ser negativos y deben ser válidos como números.
-- 3) La combinación natural (fecha, hora, linea, estacion, molinete) identifica una medición
--    de 15 minutos y debe ser, en gran medida, única (sin filas duplicadas).
-- 4) Los valores de linea deben corresponder al conjunto esperado de líneas del subte.
--
-- Umbrales de aceptación:
-- - Completitud: >= 98% de filas completas.
-- - Validez de pasajeros: >= 99.9% de valores no negativos.
-- - Unicidad: >= 99.9% de filas no duplicadas sobre la clave natural.
-- - Validez de linea: >= 99.5% de líneas dentro del conjunto esperado.

WITH fuente AS (
    SELECT *
    FROM {{ ref('subte_consolidado') }}
),
flags AS (
    SELECT
        CASE WHEN cantidad_pasajeros IS NOT NULL AND cantidad_pasajeros >= 0 THEN 1 ELSE 0 END AS pasajero_valido,
        CASE WHEN linea IN ('Línea A', 'Línea B', 'Línea C', 'Línea D', 'Línea E', 'Línea H') THEN 1 ELSE 0 END AS linea_valida,
        CASE WHEN fecha IS NOT NULL AND linea IS NOT NULL AND estacion IS NOT NULL AND cantidad_pasajeros IS NOT NULL THEN 1 ELSE 0 END AS fila_completa
    FROM fuente
),
base AS (
    SELECT
        COUNT(*) AS total_filas,
        SUM(fila_completa) AS filas_completas,
        ROUND(100.0 * SUM(fila_completa) / NULLIF(COUNT(*), 0), 2) AS porcentaje_completitud,
        SUM(pasajero_valido) AS filas_pasajeros_validos,
        ROUND(100.0 * SUM(pasajero_valido) / NULLIF(COUNT(*), 0), 2) AS porcentaje_pasajeros_validos,
        SUM(linea_valida) AS filas_linea_valida,
        ROUND(100.0 * SUM(linea_valida) / NULLIF(COUNT(*), 0), 2) AS porcentaje_linea_valida
    FROM flags
),
-- Conteo de apariciones por clave natural (incluye la hora/franja de 15 min).
-- Se usa GROUP BY (en lugar de una función de ventana) para evitar materializar
-- todas las filas en memoria sobre datasets grandes.
claves AS (
    SELECT COUNT(*) AS apariciones
    FROM fuente
    GROUP BY fecha, hora, linea, estacion, molinete
),
unicidad AS (
    SELECT
        SUM(CASE WHEN apariciones = 1 THEN 1 ELSE 0 END) AS filas_no_duplicadas,
        SUM(apariciones) AS total_filas_clave
    FROM claves
)

SELECT
    base.total_filas,
    base.filas_completas,
    base.porcentaje_completitud,

    base.filas_pasajeros_validos,
    base.porcentaje_pasajeros_validos,

    base.filas_linea_valida,
    base.porcentaje_linea_valida,

    -- Unicidad: filas cuya clave natural aparece una sola vez (no duplicadas).
    unicidad.filas_no_duplicadas,
    ROUND(100.0 * unicidad.filas_no_duplicadas / NULLIF(unicidad.total_filas_clave, 0), 4) AS porcentaje_unicidad
FROM base
CROSS JOIN unicidad
